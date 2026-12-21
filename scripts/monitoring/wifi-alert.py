"""Local sidecar for a single Linux Monitor chain. Read only its atomic state."""
import hashlib, json, os, shlex, subprocess, sys, time
from pathlib import Path

ADB = '/opt/homebrew/bin/adb'


def alert(s, now):
    if s.get('done'):
        if s.get('apk') and s.get('phase') == 'APK BASE VERIFICADO':
            return 'complete', ''
        info = s.get('diagnostics') or []
        return 'stop', ' · '.join([s.get('phase','Revisar compilación'), *info[:2]])[:195]
    if now - s.get('last',s['updated']) > 300 and s.get('phase') != 'RECUPERANDO EVIDENCIA':
        return 'offline', 'Sin datos del monitor desde hace 5 minutos. Estado de GitHub desconocido.'
    if now - s['updated'] > 900:
        return 'offline', 'Monitor sin respuesta. Comprueba GitHub Actions.'
    return 'active', ''


def adb(*args):
    return subprocess.check_output([ADB,*args],text=True,timeout=10,stderr=subprocess.DEVNULL)


def send(identity,rid,msg):
    for row in adb('devices').splitlines():
        parts=row.split()
        if len(parts)!=2 or parts[1]!='device' or not (':' in parts[0] or '_adb-tls-connect' in parts[0]):
            continue
        try:
            def shell(*args):
                return adb('-s',parts[0],'shell',shlex.join(args))
            serial=shell('getprop','ro.serialno').encode()
            if hashlib.sha256(serial).hexdigest()!=identity or shell('getprop','ro.product.model').strip()!='SM-S931B':
                continue
            result=shell('cmd','notification','post','-v','-t','Archium 2 · Revisar','archium-'+rid,msg+' · Run '+rid)
            if 'posted:' in result:
                return True
        except subprocess.SubprocessError:
            continue
    return False


def main(folder):
    os.umask(0o077)
    identity=(folder/'phone.sha').read_text().strip()
    warned=None
    while True:
        s=json.loads((folder/'state.json').read_text())
        if 'workflow_id' not in s and not s.get('done'):
            time.sleep(3)
            continue
        if s['sha']!=folder.name or s.get('workflow_id')!=374833289:
            raise ValueError('Unexpected build')
        rid=s['rid']
        kind,msg=alert(s,time.time())
        if kind=='active':
            warned=None
        if msg and warned!=(rid,kind):
            try:
                if send(identity,rid,msg):
                    warned=(rid,kind)
                    kind='sent-'+kind
            except subprocess.SubprocessError:
                pass
        (folder/'wifi.status').write_text(f'{rid} {kind} {int(time.time())}\n')
        if kind in ('sent-stop','complete'):
            return
        time.sleep(30)


if __name__=='__main__':
    main(Path(sys.argv[1]))
