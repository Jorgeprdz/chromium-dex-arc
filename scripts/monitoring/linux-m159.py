"""Terminal-only Mac front end to the M159 reporter and R5 persistent monitor."""
import curses as c
import hashlib, json, os, re, runpy, shlex, signal, subprocess as sp, sys, threading, time, zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / 'scripts'
R5 = runpy.run_path(str(SCRIPTS/'archium-r5-monitor.py'))
REPO = R5['REPO']
BRANCH = 'feat/archium-2-mobile'
PIN = json.loads((ROOT/'config/archium2-upstream.json').read_text())
SHA = os.getenv('ARCHIUM_RUN_EXPECTED_SHA', '')
SESSION = os.getenv('ARCHIUM_SESSION', '')
OUT = Path(os.getenv('ARCHIUM_REPORT_DIR',str(Path.home()/'Downloads')))
STORE = ROOT/'.git'/'linux-monitor'/SHA
CERT = '32a2fc74d731105859e5a85df16d95f102d85b22099b8064c5d8915c61dad1e0'
AGAIN = threading.Event()
STATE = {}
LOGO = """
 █████╗ ██████╗  ██████╗██╗  ██╗██╗██╗   ██╗███╗   ███╗
██╔══██╗██╔══██╗██╔════╝██║  ██║██║██║   ██║████╗ ████║
███████║██████╔╝██║     ███████║██║██║   ██║██╔████╔██║
██╔══██║██╔══██╗██║     ██╔══██║██║██║   ██║██║╚██╔╝██║
██║  ██║██║  ██║╚██████╗██║  ██║██║╚██████╔╝██║ ╚═╝ ██║
╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝╚═╝ ╚═════╝ ╚═╝     ╚═╝
""".strip('\n').splitlines()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def cmd(*args, timeout=60):
    return sp.check_output(args, text=True, timeout=timeout, stderr=sp.PIPE,
                           stdin=sp.DEVNULL, cwd=ROOT)


def api(path):
    return json.loads(cmd('gh','api',f'repos/{REPO}/actions/{path}',timeout=22))


def identify(r, rid):
    check(str(r['id']) == rid and r['head_sha'] == SHA and r['head_branch'] == BRANCH
          and r['event'] == 'workflow_dispatch' and r['path'].split('@')[0] ==
          '.github/workflows/runner-probe.yml' and r['repository']['full_name'] == REPO,
          'RUN, SHA, rama o workflow incompatible')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def verify(folder):
    apk = folder/'Archium.apk'
    receipt = json.loads((folder/'BUILD-RECEIPT.json').read_text())
    digest = sha(apk)
    check(receipt['archium']==SHA and receipt['chromium']==PIN['revision']
          and receipt['apk_sha256']==digest and receipt['target']=='chrome_public_apk'
          and receipt['abi']=='arm64-v8a' and receipt['package']=='app.archium.android'
          and int(receipt['version_code'])>808600074,'Recibo APK incompatible')
    sums = {}
    for line in (folder/'SHA256SUMS').read_text().splitlines():
        h, name = line.split()
        check(Path(name).name == name and sha(folder/name)==h,'SHA-256 incorrecto')
        sums[name]=h
    check(sums.get('Archium.apk')==digest,'Falta SHA-256 del APK')
    sdk = Path.home()/'Library/Android/sdk/build-tools/36.0.0'
    cert = cmd(sdk/'apksigner','verify','--print-certs',apk)
    check(re.findall(r'Signer #\d+ certificate SHA-256 digest: (\w+)',cert)==[CERT],
          'Firma incompatible')
    info = cmd(sdk/'aapt2','dump','badging',apk)
    check("package: name='app.archium.android'" in info and
          f"versionName='{PIN['version']}'" in info and
          f"versionCode='{receipt['version_code']}'" in info and
          "native-code: 'arm64-v8a'" in info,'Manifest incompatible')
    with zipfile.ZipFile(apk) as z:
        libs=[n for n in z.namelist() if n.startswith('lib/') and n.endswith('.so')]
        check(libs and 'classes.dex' in z.namelist() and not z.testzip(),'ZIP o DEX incorrecto')
        for n in libs:
            with z.open(n) as f:
                header=f.read(20)
            check(n.startswith('lib/arm64-v8a/') and header[:6]==b'\x7fELF\x02\x01'
                  and header[18:20]==b'\xb7\0','Biblioteca distinta de ARM64')
    return [str(apk),f'{apk.stat().st_size} bytes',digest,'Firma, SHA-256 y ARM64 verificados']


def save(s):
    global STATE
    s['pid']=os.getpid()
    s['updated']=time.time()
    R5['save_state'](STORE,s)
    STATE=dict(s)


def event(s, reason):
    marker=STORE/(s['rid']+'.event')
    if marker.exists():
        return
    prompt=(f"Retoma Archium 2 en {ROOT}, rama {BRANCH}, SHA {SHA}, run {s['rid']}. "
            f"Consulta {STORE}/state.json y el ZIP en Downloads si existe. "
            "Verifica los datos, diagnostica y continúa el encargo integral con los anexos 01 y 02. "
            "No repitas stages completos. Al lanzar otro build abre el monitor y pausa.")
    argv=['codex','exec','resume','--skip-git-repo-check',SESSION,prompt]
    with marker.open('x') as f:
        f.write(reason+'\n'+shlex.join(argv)+'\n')
    sp.run(['osascript','-e',f'display notification "Run {s["rid"]} · {reason[:55]}" with title "Archium M159"'],
           stderr=sp.DEVNULL,stdout=sp.DEVNULL)
    if (os.getenv('ARCHIUM_WAKE')=='1' and re.fullmatch('[0-9a-f-]{36}',SESSION)
            and list((Path.home()/'.codex/sessions').glob(f'**/*{SESSION}.jsonl'))
            and cmd('git','rev-parse','HEAD').strip()==SHA):
        with (STORE/(s['rid']+'.resume.log')).open('a') as log:
            p=sp.Popen(argv,cwd=Path.home(),stdin=sp.DEVNULL,stdout=log,stderr=log,
                       start_new_session=True,env={k:v for k,v in os.environ.items()
                       if not k.startswith(('ARCHIUM_', 'CODEX_THREAD'))})
        s['wake']=f'Codex PID {p.pid} · comprobar registro'
    else:
        s['wake']=f'Recuperación en {marker}'
    save(s)
    if 'p' in locals():
        try:
            status=p.wait(timeout=12)
        except sp.TimeoutExpired:
            return
        if status:
            s['wake']='Reanudación fallida. Recuperación en '+str(marker)
            save(s)
            sp.run(['osascript','-e','display notification "Reanudación fallida. Abre el chat de Archium." with title "Archium M159"'])


def classify(log, failed, result):
    if 'Native build reached the hosted runner budget' in log:
        return 'Timeout nativo antes de empaquetar'
    if result == 'cancelled':
        return 'Cancelación'
    for pattern,text in [('no space left|less than 5 GiB|ENOSPC','Espacio insuficiente'),
                         ('out of memory|oom-kill|java.lang.OutOfMemory','Memoria agotada'),
                         ('connection reset|could not resolve|network is unreachable','Red del runner'),
                         ('timed out|time limit|timeout expired','Timeout')]:
        if re.search(pattern,log,re.I):
            return text
    if result == 'timed_out':
        return 'Timeout'
    if re.search('checkpoint|continuation',failed,re.I):
        return 'Checkpoint o continuidad'
    if re.search('Native|Java|Package|GN',failed):
        return 'Compilación'
    return 'Infraestructura o validación'


def report(s, run, steps):
    rid=s['rid']
    prefix='ARCHIUM-M159-RUN-'+rid
    root=OUT/(prefix+'-artifacts')
    archive=OUT/(prefix+'.zip')
    env=dict(os.environ,ARCHIUM_MONITOR='report',ARCHIUM_NOTIFY='0',
             ARCHIUM_HISTORY=str(STORE/'state.json'))
    if not archive.exists():
        with (STORE/(rid+'.report.log')).open('a') as f:
            sp.run(['bash',SCRIPTS/'monitor-archium-run.sh',rid],env=env,cwd=ROOT,
                   stdout=f,stderr=f,check=True,timeout=600)
    with zipfile.ZipFile(archive) as z:
        identity=json.loads(z.read('identity.json'))
        check(identity['commit']==SHA and str(identity['run_id'])==rid,'ZIP de otro run')
        logs=z.read('jobs.log').decode(errors='replace') if 'jobs.log' in z.namelist() else ''
        failed=z.read('failed-jobs.log').decode(errors='replace') if 'failed-jobs.log' in z.namelist() else ''
        items=json.loads(z.read('artifacts.json'))['artifacts']
    s['report']=str(archive)
    for filename in ['compiler-cache.log','capacity.log','final-disk.txt']:
        file=root/'ARCHIUM-M159-evidence'/filename
        if file.exists():
            s.setdefault('resources',[]).extend(line[:150] for line in file.read_text(errors='replace').splitlines()
                if re.search(r'logical CPUs|Mem:|free_after_bytes|effective_ram|Cache size|Cacheable calls|Hits:|Misses:|/dev/',line))
    s['artifacts']=[f"{a['id']}  {a['name']}  {a['size_in_bytes']:,} B" for a in items]
    s['logs']=[x.split('\t')[-1][:240] for x in (failed or logs).splitlines() if '##[command]' not in x][-200:]
    ok={x['name'] for x in steps if x['conclusion']=='success'}
    errors=[x['name'] for x in steps if x['conclusion'] in ('failure','timed_out','cancelled')]
    numbers=re.findall(r'\[(\d+)/(\d+) [\d.]+ s\] (?:CXX|CC|SOLINK)',logs)
    if numbers:
        s['ninja']='/'.join(numbers[-1])
    manifest=root/'archium-m159-java-checkpoint-manifest/checkpoint.json'
    s['history']=s['history']+[dict(id=rid,result=run['conclusion'],start=run['created_at'],
                                    end=run['updated_at'],steps=s['steps'],report=str(archive))]
    if manifest.exists():
        m=json.loads(manifest.read_text())
        payload=next((a for a in items if a['name']=='archium-m159-java-checkpoint-payload' and not a['expired']),None)
        check(payload and m['stage']=='native' and m['commit']==SHA and m['revision']==PIN['revision']
              and m['tag']==f'archium-m159-java-checkpoint-{rid}' and m['abi']=='arm64-v8a'
              and m['parent']==s.get('parent','') and m['native']['objects']>0,
              'Checkpoint incompatible')
        R5['load_module']('archium-checkpoint').validate_manifest(m,{'commit':SHA})
        check(sum(p['bytes'] for p in m['parts'])<=payload['size_in_bytes'],'Payload truncado')
        s['checkpoint']=[f"Run {rid}   {m['native']['objects']:,} objetos   {payload['size_in_bytes']:,} B",
                         'Manifest SHA-256 '+sha(manifest),f"libchrome linked={m['linked']}"]
        s['history'][-1]['checkpoint']=s['checkpoint']
    if (errors==['Report pending native target'] and
            'Verify remote checkpoint and queue one continuation' in ok):
        check(manifest.exists() and not m['linked'],'Falta recibo de continuación')
        pattern=rf'https://github.com/{REPO}/actions/runs/(\d+)'
        candidates={x for x in re.findall(pattern,logs) if int(x)>int(rid)}
        check(len(candidates)<=1,'Continuación ambigua')
        s.update(transition=next(iter(candidates),'pending'),phase='CHECKPOINT GUARDADO',
                 dispatch_end=run['updated_at'],dispatch_start=next(x['started_at'] for x in steps
                 if x['name']=='Verify remote checkpoint and queue one continuation'))
        return
    if run['conclusion']=='success':
        check('Verify APK structure, certificate and SHA-256' in ok and
              'Publish signed APK and verification' in ok,'Falta verificación del APK')
        s['apk']=verify(root/'ARCHIUM-M159-arm64')
        s['phase']='APK BASE VERIFICADO'
    else:
        codes=re.findall(r'exit code (\d+)',failed)
        s['diagnostics']=[classify(failed,','.join(errors),run['conclusion']),
                          'Paso: '+', '.join(errors),'Código: '+(codes[-1] if codes else 'N/A'),
                          'Último OK previo: '+next((x['name'] for x in reversed(steps[:next(
                              (i for i,x in enumerate(steps) if x['name'] in errors),len(steps))])
                              if x['conclusion']=='success'),'N/A')]
        s['phase']='BUILD INTERRUPTED'
    s['end']=datetime.fromisoformat(run['updated_at']).timestamp()
    s['done']=True


def next_run(s):
    if s['transition']=='pending':
        runs=api('workflows/runner-probe.yml/runs?branch=feat%2Farchium-2-mobile&per_page=12')
        ids=[str(r['id']) for r in runs['workflow_runs'] if r['head_sha']==SHA
             and r['actor']['login']=='github-actions[bot]' and
             s['dispatch_start']<=r['created_at']<=s['dispatch_end'] and int(r['id'])>int(s['rid'])]
        check(len(ids)==1,'Continuación automática no identificada de forma única')
        target=ids[0]
    else:
        target=s['transition']
    r=api('runs/'+target)
    identify(r,target)
    check(r['workflow_id']==s['workflow_id'] and r['actor']['login']=='github-actions[bot]'
          and s['dispatch_start']<=r['created_at']<=s['dispatch_end'],'Origen de continuación inválido')
    s.update(parent=s['rid'],rid=target,transition='',phase='REANUDANDO',steps=[],ninja='N/A')


def phone(identity):
    for line in cmd('adb','devices').splitlines():
        parts=line.split()
        if len(parts)!=2 or parts[1]!='device' or not (':' in parts[0] or '_adb-tls-connect' in parts[0]):
            continue
        args=['adb','-s',parts[0],'shell','getprop']
        try:
            serial=cmd(*args,'ro.serialno')
            if hashlib.sha256(serial.encode()).hexdigest()!=identity:
                continue
            check(cmd(*args,'ro.product.model').strip()=='SM-S931B','Modelo inesperado')
            check('arm64-v8a' in cmd(*args,'ro.product.cpu.abilist').strip().split(','),'ABI incompatible')
            check(int(cmd(*args,'ro.build.version.sdk'))>=29,'Android incompatible')
            return parts[0],serial.strip()
        except sp.SubprocessError:
            continue


def fetch_verified(s):
    import tempfile
    rid=s['rid']
    name='ARCHIUM-M159-arm64'
    items=api('runs/'+rid+'/artifacts?per_page=100')['artifacts']
    choices=[a for a in items if a['name']==name and not a['expired']]
    if not choices:
        raise OSError('Esperando publicación del APK')
    check(len(choices)==1,'Artefacto ambiguo')
    item=choices[0]
    check(0<item['size_in_bytes']<2*1024**3,'Tamaño de artefacto inesperado')
    dest=OUT/('ARCHIUM-M159-RUN-'+rid+'-artifacts')
    dest.mkdir(parents=True,exist_ok=True)
    folder=dest/name
    if not folder.exists():
        with tempfile.TemporaryDirectory(dir=dest) as tmp:
            archive=Path(tmp)/'download.zip'
            with archive.open('wb') as output:
                sp.run(['gh','api',f"repos/{REPO}/actions/artifacts/{item['id']}/zip"],
                       stdout=output,stderr=sp.PIPE,check=True,timeout=540)
            check(item['digest']=='sha256:'+sha(archive),'Digest de GitHub incorrecto')
            payload=Path(tmp)/'verified'
            with zipfile.ZipFile(archive) as z:
                check(len(z.namelist())==len(set(z.namelist())) and
                      all(Path(n).name==n and n not in ('','.','..') for n in z.namelist())
                      and sum(x.file_size for x in z.infolist())<2*1024**3,'ZIP de artefacto inesperado')
                z.extractall(payload)
            verify(payload)
            payload.rename(folder)
    s['apk']=verify(folder)
    s['artifact_id']=item['id']


def install_phone(s):
    if s.get('install_final'):
        return
    if not s.get('apk'):
        s['install']='Descargando y comprobando firma, SHA-256 y ABI'
        save(s)
        fetch_verified(s)
    device=phone((STORE.parent/'phone.sha').read_text().strip())
    if not device:
        s['install']='Esperando al S25 por Wi-Fi'
        return
    sdk=Path.home()/'Library/Android/sdk/build-tools/36.0.0'
    info=dict(run_id=s['rid'],expected_sha=SHA,apk_path=s['apk'][0],apk_sha256=s['apk'][2],
              adb_update=dict(serial=device[0],hardware_serial=device[1],
                              apksigner=str(sdk/'apksigner'),aapt2=str(sdk/'aapt2')))
    folder=STORE/('adb-'+s['rid'])
    def execute(args):
        if 'install' in args:
            check(sha(Path(info['apk_path']))==info['apk_sha256'],'El APK cambió')
            s['install']='Instalando con adb install -r'
        elif 'pull' in args and 'installed-after' in str(args[-1]):
            s['install']='Verificando APK instalado'
        else:
            return updater['command'](args)
        save(s)
        return updater['command'](args)
    s['install']='Comparando versión y firma actuales'
    save(s)
    updater=runpy.run_path(str(SCRIPTS/'archium-r5-adb-update.py'))
    result=updater['update'](info,folder,run=execute)
    status=result['status']
    s['install']=status
    if status=='INSTALL_PENDING_DEVICE':
        return
    s['install_final']=True
    s['install_receipt']=str(folder/'adb-install-receipt.json')
    if status=='INSTALL_SUCCESS':
        s['install']='Instalado y verificado · '+result['version_code']
        message='Archium instalado y verificado en el S25'
    else:
        message='Revisar instalación de Archium · '+status
    save(s)
    sp.run(['osascript','-e',f'display notification "{message}" with title "Archium M159"'],
           stdout=sp.DEVNULL,stderr=sp.DEVNULL)


def poll(s):
    if s.get('transition'):
        next_run(s)
    rid=s['rid']
    run=api('runs/'+rid)
    identify(run,rid)
    jobs=api('runs/'+rid+'/jobs?per_page=100')['jobs']
    job=next((j for j in jobs if 'M159 signed APK' in j['name']),{})
    steps=job.get('steps',[])
    active=next((x for x in steps if x['status']=='in_progress'),{})
    def line(x):
        status=x['conclusion'] or x['status']
        tag={'success':' OK ','failure':'FAIL','cancelled':' !! ','skipped':'SKIP',
             'in_progress':' >> ','queued':' .. ','pending':' -- '}.get(status,' !! ')
        if status=='in_progress' and 'checkpoint' in x['name'].lower():
            tag='LOAD' if 'Restore' in x['name'] else 'SAVE'
        return f"[{tag}] "+re.sub('@[a-f0-9]{40}', '', x['name'])
    s.setdefault('start',run['created_at'])
    s.update(workflow_id=run['workflow_id'],job=job.get('name','N/A'),runner=job.get('runner_name') or 'N/A',
             os=', '.join(job.get('labels',[])),steps=[line(x) for x in steps],
             stage=active.get('name',run['status']),stage_start=active.get('started_at'),
             phase='ARCHIUM BUILD MONITOR',network='',run_start=run['created_at'],
             logs=[(x.get('completed_at') or x['started_at'])[11:19]+' '+line(x)
                   for x in steps if x.get('started_at')],last=time.time())
    save(s)
    passed={x['name'] for x in steps if x['conclusion']=='success'}
    if s.get('auto_install') and {'Publish signed APK and verification',
                                  'Verify APK structure, certificate and SHA-256'} <= passed:
        install_phone(s)
        save(s)
    if run['status']=='completed':
        s.update(phase='RECUPERANDO EVIDENCIA')
        save(s)
        report(s,run,steps)
        save(s)


def worker(s):
    failures=0
    while not s.get('done'):
        AGAIN.clear()
        try:
            poll(s)
            failures=0
        except (sp.SubprocessError,OSError) as exc:
            failures+=1
            s['network']='GitHub o herramienta local sin respuesta · reintento '+str(failures)
            if failures>=5 and s.get('phase')=='RECUPERANDO EVIDENCIA':
                s.update(done=True,phase='REVISAR EVIDENCIA',diagnostics=[type(exc).__name__])
        except Exception as exc:
            s.update(done=True,phase='REVISAR CONTINUIDAD',diagnostics=[type(exc).__name__,str(exc)[:160]])
        save(s)
        if not s.get('done'):
            AGAIN.wait(30)
    while s.get('auto_install') and s.get('apk') and not s.get('install_final') and not s.get('diagnostics'):
        try:
            install_phone(s)
        except (sp.SubprocessError,OSError):
            s['install']='Esperando conexión Wi-Fi'
        except ValueError as exc:
            s.update(install_final=True,install=str(exc))
        save(s)
        if not s.get('install_final'):
            AGAIN.wait(30)
            AGAIN.clear()
    event(s,s['phase'])


def duration(t):
    if not t:
        return 'N/A'
    n=max(0,int((STATE.get('end') or time.time())-datetime.fromisoformat(t).timestamp()))
    return f'{n//3600:02}:{n//60%60:02}:{n%60:02}'


def render(s,w,h,view=0,offset=0):
    # Each row is a list of (text, colour pair). Curses diffs the virtual screen.
    rows=[]
    def row(text='',style=1):
        rows.append([(text[:w].center(w),style)])
    name=s.get('phase','CONECTANDO')
    tick=int(time.monotonic()*4)
    spin='/-\\|'[tick%4] if not s.get('done') else '*'
    if w>=58 and h>=24 and view==0:
        for t in LOGO:
            row(t,2)
        row('CHROMIUM BUILD SYSTEM    /    ANDROID ARM64    /    FROST 2.0',3)
    else:
        row('A R C H I U M   /   M159   /   ANDROID ARM64',2)
    row('  '+name+'  ',7 if s.get('diagnostics') else 6 if s.get('apk') else 4)
    width=min(134,w-4)
    margin=(w-width)//2
    def panel(title,lines):
        rows.append([(' '*margin,1),('╔'+(' '+title+' ')[:width-2].center(width-2,'═')+'╗',2)])
        for line in lines:
            text=re.sub(r'[\x00-\x1f\x7f]',' ',line)
            style=7 if '[FAIL]' in text else 4 if any(x in text for x in ('[ >> ]','[SAVE]','[LOAD]')) else 5
            rows.append([(' '*margin,1),('║',2),(' '+text[:width-4].ljust(width-4)+' ',style),
                         ('║',2),(' ',8)])
        rows.append([(' '*margin,1),('╚'+'═'*(width-2)+'╝',2),(' ',8)])
        rows.append([(' '*(margin+1),1),(' '*width,8)])
    rid=s.get('rid','N/A')
    steps=s.get('steps',[])
    current=s.get('stage','GitHub Actions')
    history=[line for item in s.get('history',[]) for line in
             [f"RUN {item['id']}  {item['result']}  {item['end']}"]+item['steps']]
    stamp=time.strftime('%H:%M:%S',time.localtime(s.get('last',0))) if s.get('last') else 'N/A'
    elapsed=duration(s.get('start'))
    info=[f"Chromium {PIN['version']}   ARM64   {BRANCH}",f"Run {rid}   SHA {SHA}",
          f"Workflow runner-probe.yml   {s.get('job','')}",'Inicio UTC  '+s.get('start','N/A')]
    checkpoint=s.get('checkpoint', ['Sin checkpoint confirmado'])+[t for t in steps if
                re.search('cache|checkpoint|continuation',t,re.I)]
    runtime=[f"{s.get('runner','N/A')}   {s.get('os','')}",'CPU   N/A     RAM   N/A     Disco   N/A     Paralelismo   N/A',
             'Caché   N/A     Métricas no expuestas en el API de jobs']
    adb_status='ADB Wi-Fi / S25   '+s.get('install','Inactivo')
    if view:
        tabs={1:('AYUDA',['F1 / H   Ayuda','F2 / L   Eventos y registros','F3 / S   Historial de etapas',
              'F4 / A   Artefactos','F5 / R   Consultar GitHub','F6 / U   Runner','F7 / C   Checkpoints',
              'F8 / D   Diagnóstico','F9 / B   Resumen','F10 / Q  Cerrar monitor y mantener GitHub Actions',
              'ESC      Volver     Flechas y páginas para recorrer','Consultas cada 30 s. Barra animada sin porcentaje.']),
              2:('LOGS',list(reversed(s.get('logs',[])))),3:('STAGES',steps+history),
              4:('APK / ADB',[adb_status,s.get('install_receipt','')]+s.get('apk',[])+s.get('artifacts',[])),6:('RUNNER',runtime+s.get('resources',[])),
              7:('CHECKPOINTS',checkpoint+[t for item in s.get('history',[]) for t in item.get('checkpoint',[])]),
              8:('DIAGNÓSTICOS',s.get('diagnostics',[])+[s.get('network') or 'Sin alerta local',s.get('report','ZIP pendiente'),s.get('wake','')]),
              9:('RESUMEN',info+[current,'Tiempo '+elapsed]+s.get('apk',[])+checkpoint)}
        title,lines=tabs[view]
        wrapped=[x[i:i+width-4] for x in lines for i in range(0,len(x),width-4)] or ['N/A']
        panel(title,wrapped[min(offset,max(0,len(wrapped)-h+7)):][:h-7])
    else:
        panel('SYSTEM INFORMATION',info[:4 if h>=39 else 2])
        if s.get('done'):
            panel('APK BASE' if s.get('apk') else 'DIAGNÓSTICO',
                  (s.get('apk') or s.get('diagnostics',[]))+[s.get('report',''),s.get('wake','')])
        else:
            n=width-12
            pos=int(abs((tick%(2*(n-6)))-(n-6)))
            bar='░'*pos+'█'*6+'░'*(n-pos-6)
            panel('CURRENT OPERATION',[f'[{spin}] '+current,'['+bar+']',
                  f"Total {elapsed}   Etapa {duration(s.get('stage_start'))}   ETA N/A   API {stamp}",
                  f"Ninja {s.get('ninja','N/A')}    Slice N/A    Ciclo {len(s.get('history',[]))+1}"])
        free=h-len(rows)-2
        if 0<free<4 and steps:
            row('  '.join(t[:32] for t in steps if '[ OK ]' in t)[-min(74,w):],3)
        if free>=14:
            panel('CHECKPOINT SYSTEM',checkpoint[:2])
            free=h-len(rows)-2
        if free>=9:
            panel('LIVE BUILD LOG',s.get('logs',[])[-2:] or ['N/A'])
            free=h-len(rows)-2
        if free>=4 and steps:
            at=next((i for i,x in enumerate(steps) if current in x),0)
            start=max(0,min(at-(free-3)//2,len(steps)-free+3))
            panel('BUILD PROGRESS',steps[start:start+free-3])
    if not view and s.get('auto_install'):
        rows=rows[:h-3]
        row(adb_status,6 if 'Instalado' in adb_status else 4)
    rows=rows[:h-2]
    while len(rows)<h-2:
        row()
    row(s.get('network') or f'GitHub Actions  /  {rid}  /  {elapsed}  /  {stamp}  /  30 s',3)
    row('F1 Help  F2 Logs  F3 Stages  F4 APK/ADB  R Sync  C Checkpoint  ESC Back  Q Exit',5)
    return rows


def ui(screen):
    c.curs_set(0)
    c.set_escdelay(45)
    screen.timeout(220)
    screen.keypad(True)
    for i,(fg,bg) in enumerate([(15,19),(11,19),(14,19),(11,18),(0,7),(10,18),(15,1),(0,0)],1):
        c.init_pair(i,fg if c.COLORS>=256 else fg%8,bg if c.COLORS>=256 else (4 if bg>=18 else bg))
    screen.bkgd(' ',c.color_pair(1))
    view=offset=0
    keys={ord(k):v for k,v in zip('hlsarucdbq',range(1,11))}
    keys.update({c.KEY_F0+i:i for i in range(1,11)})
    while True:
        h,w=screen.getmaxyx()
        if w>=40 and h>=10:
            for y,line in enumerate(render(STATE,w,h,view,offset)):
                x=0
                for part,color in line:
                    try:
                        screen.addnstr(y,x,part,w-x,c.color_pair(color)|(c.A_BOLD if color in (2,4,7) else 0))
                    except c.error:
                        pass
                    x+=len(part)
                if x<w:
                    screen.move(y,x)
                    screen.clrtoeol()
        else:
            screen.erase()
            screen.addnstr(0,0,'Archium · ampliar Terminal',max(0,w-1))
        screen.refresh()
        if not (STORE/'ui.ready').exists():
            (STORE/'ui.ready').write_text(f'{os.getpid()} {w}x{h} colors={c.COLORS}')
        k=screen.getch()
        if 65<=k<=90:
            k+=32
        if k==c.KEY_RESIZE:
            screen.erase()
        elif k in (c.KEY_DOWN,c.KEY_NPAGE,c.KEY_UP,c.KEY_PPAGE):
            offset=max(0,offset+{c.KEY_DOWN:1,c.KEY_UP:-1,c.KEY_PPAGE:7-h,c.KEY_NPAGE:h-7}[k])
        elif k==27:
            view=offset=0
        elif k in keys:
            v=keys[k]
            if v==10:
                break
            if v==5:
                AGAIN.set()
            else:
                view=0 if view==v else v
                offset=0


if __name__=='__main__':
    os.umask(0o077)
    check(re.fullmatch('[0-9a-f]{40}',SHA) and sys.argv[1].isdigit(),'Falta SHA o RUN_ID')
    lock=R5['acquire_lock'](STORE)
    (STORE/'ui.ready').unlink(missing_ok=True)
    statefile=STORE/'state.json'
    state=json.loads(statefile.read_text()) if statefile.exists() else {}
    if state.get('initial')!=sys.argv[1]:
        state=dict(initial=sys.argv[1],rid=sys.argv[1],sha=SHA,history=[],session=SESSION,parent=os.getenv("ARCHIUM_PARENT_RUN",""))
    if os.getenv('ARCHIUM_INSTALL_S25')==state['initial']:
        state['auto_install']=True
        state.setdefault('install','Esperando APK verificado')
    save(state)
    signal.signal(signal.SIGTERM,lambda *_: sys.exit(0))
    threading.Thread(target=worker,args=(state,),daemon=True).start()
    c.wrapper(ui)
