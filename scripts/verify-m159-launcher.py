"""Verify the compiled Android entry point even when badging omits aliases."""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def parse(text):
    root = ET.Element('root')
    stack = [(-1, root)]
    for line in text.splitlines():
        item = re.match(r'^( *)E: (\S+)', line)
        if item:
            indent = len(item[1])
            while stack[-1][0] >= indent:
                stack.pop()
            stack.append((indent, ET.SubElement(stack[-1][1], item[2])))
            continue
        attr = re.match(r' +A: (?:http://schemas.android.com/apk/res/android|android):'
                        r'(\w+)(?:\(0x[\da-fA-F]+\))?=("[^"]*"|\S+)', line)
        if attr:
            stack[-1][1].set(attr[1], attr[2].strip('"'))
    return root


def verify(text, badging):
    app = parse(text).find('manifest/application')
    if app is None or not app.get('label') or app.get('enabled', 'true') != 'true':
        raise ValueError('Missing application label or disabled application')
    if "application-label:'Archium'" not in badging.splitlines():
        raise ValueError('Wrong application label')
    for line in badging.splitlines():
        if line.startswith('launchable-activity:') and not re.search(r" label='(Archium)?'", line):
            raise ValueError('Unexpected launcher label in AAPT2 badging')
    activities = {x.get('name'): x for x in app.findall('activity')}
    entries = []
    for node in list(activities.values()) + app.findall('activity-alias'):
        for intent in node.findall('intent-filter'):
            if (intent.find("action[@name='android.intent.action.MAIN']") is None or
                    intent.find("category[@name='android.intent.category.LAUNCHER']") is None):
                continue
            target = node if node.tag == 'activity' else activities.get(node.get('targetActivity'))
            if target is None or not node.get('name') or node.get('exported') != 'true':
                raise ValueError('Missing launcher target or non-exported entry point')
            for element in (target, node, intent):
                if element.get('enabled', 'true') != 'true':
                    raise ValueError('Disabled launcher entry')
                if element.get('label', app.get('label')) not in ('Archium', app.get('label')):
                    raise ValueError('Launcher label differs from application label')
            entries.append(dict(kind=node.tag, name=node.get('name'), target=target.get('name')))
    if not entries:
        raise ValueError('No MAIN + LAUNCHER filter in compiled manifest')
    return entries


if __name__ == '__main__':
    print(json.dumps(verify(*(Path(p).read_text() for p in sys.argv[1:]))))
