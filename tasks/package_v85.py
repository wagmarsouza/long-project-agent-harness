"""Validate and package the uninstalled Control 8.5 skill on the retained 8.4 runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

REPO = Path(__file__).resolve().parents[1]
RUNTIME = REPO / 'harnesses/v8.4'
SKILL = REPO / 'skills/skill-harness-v8-5'
TEXT = {'.py', '.md', '.txt', '.json', '.yaml', '.yml', '.toml', '.csv'}


def files(root):
    return sorted((p for p in root.rglob('*') if p.is_file() and
                  '__pycache__' not in p.parts and p.suffix not in {'.pyc', '.pyo'} and
                  not any(x.startswith('.') for x in p.relative_to(root).parts)),
                  key=lambda p: p.relative_to(root).as_posix())


def canonical(path):
    raw = path.read_bytes()
    return raw.decode('utf-8').replace('\r\n', '\n').encode('utf-8') if path.suffix in TEXT else raw


def identities(root, excluded=()):
    excluded = set(excluded)
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in files(root) if p.relative_to(root).as_posix() not in excluded}


def validate_and_manifest():
    for path in files(SKILL):
        if path.name != 'MANIFEST.json':
            path.write_bytes(canonical(path))

    for folder in ('scripts', 'tests', 'examples'):
        if identities(RUNTIME / folder) != identities(SKILL / folder):
            raise ValueError(f'Control 8.5 {folder} diverges from the retained 8.4 runtime')
    runtime_references = identities(RUNTIME / 'references')
    skill_references = identities(SKILL / 'references', ('harness_v8.4.txt', 'v85-continuity.md'))
    if runtime_references != skill_references:
        raise ValueError('Control 8.5 inherited references diverge from the retained 8.4 runtime')
    if identities(RUNTIME / 'templates') != identities(SKILL / 'assets/templates'):
        raise ValueError('Control 8.5 templates diverge from the retained 8.4 runtime')
    if canonical(RUNTIME / 'requirements.txt') != canonical(SKILL / 'requirements.txt'):
        raise ValueError('Control 8.5 requirements diverge from the retained 8.4 runtime')
    core_body = (RUNTIME / 'CORE.md').read_text(encoding='utf-8').split('\n', 1)[1]
    if core_body not in (SKILL / 'SKILL.md').read_text(encoding='utf-8'):
        raise ValueError('Control 8.5 skill does not retain the complete 8.4 core')

    entries = [{'path': p.relative_to(SKILL).as_posix(), 'bytes': len(p.read_bytes()),
                'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
               for p in files(SKILL) if p.name != 'MANIFEST.json']
    document = {'version': '8.5', 'canonical_text': 'UTF-8 LF', 'files': entries,
                'manifest_excludes_itself': True}
    (SKILL / 'MANIFEST.json').write_text(json.dumps(document, indent=2) + '\n', encoding='utf-8', newline='\n')


def archive(output):
    root_name = 'skill-harness-v8-5'
    staged = output / root_name
    shutil.copytree(SKILL, staged, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo'))
    destination = output / 'skill-harness-v8_5.zip'
    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED) as package:
        for path in files(staged):
            info = zipfile.ZipInfo(root_name + '/' + path.relative_to(staged).as_posix(), (2026, 12, 8, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            package.writestr(info, path.read_bytes())
    with zipfile.ZipFile(destination) as package:
        manifest = json.loads(package.read(root_name + '/MANIFEST.json'))
        expected = {root_name + '/' + row['path'] for row in manifest['files']}
        if set(package.namelist()) != expected | {root_name + '/MANIFEST.json'}:
            raise ValueError('Archive file set differs from the manifest')
        for row in manifest['files']:
            data = package.read(root_name + '/' + row['path'])
            if len(data) != row['bytes'] or hashlib.sha256(data).hexdigest() != row['sha256']:
                raise ValueError('Archive resource differs: ' + row['path'])
    return {'file': destination.name, 'files': len(manifest['files']),
            'sha256': hashlib.sha256(destination.read_bytes()).hexdigest(), 'manifest_verified': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='New, absent release directory; never an agent installation path')
    args = parser.parse_args()
    validate_and_manifest()
    if args.output:
        output = args.output.resolve()
        if output.exists():
            raise SystemExit('Choose a new output directory; existing artifacts are not overwritten')
        output.mkdir(parents=True)
        receipt = archive(output)
        (output / 'archive-verification.json').write_text(json.dumps([receipt], indent=2) + '\n', encoding='utf-8')
        print(json.dumps(receipt))
    else:
        print(json.dumps({'resources_validated': True, 'installed': False}))


if __name__ == '__main__':
    main()
