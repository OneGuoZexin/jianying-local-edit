from pathlib import Path
import sys, os, subprocess, json, shutil, tempfile, struct


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    """Exercise the real CLI on a disposable, media-free timeline."""
    check(sys.platform == 'win32' and struct.calcsize('P') == 8 and sys.version_info[:2] == (3, 11),
          '请使用 Windows 64 位 Python 3.11，例如 py -3.11 -B scripts/check_install.py。')
    cli = Path(__file__).resolve().with_name('jy.py')
    old, new = '周六上午', '周六下午见'
    with tempfile.TemporaryDirectory(prefix='jy-skill-') as d:
        workspace = Path(d)
        draft, job = workspace / '临时 草稿', workspace / 'review'
        draft.mkdir()
        content = json.dumps({'text': old, 'styles': [{'range': [0, len(old)], 'size': 12}]})
        mat = {'id': 'text1', 'type': 'text', 'content': content,
               'words': {'start_time': [], 'end_time': [], 'text': []}}
        segment = {'id': 'seg1', 'material_id': mat['id'], 'extra_material_refs': ['anim'],
                   'target_timerange': {'start': 0, 'duration': 1000000}}
        blank = {'id': 'anim', 'type': 'sticker_animation',
                 'multi_language_current': 'none', 'animations': []}
        data = {'id': 'example', 'duration': 3000000, 'fps': 30,
                'tracks': [{'type': 'text', 'segments': [segment]}],
                'materials': {'texts': [mat], 'material_animations': [blank]}}
        main_file = draft / 'draft_content.json'
        meta = draft / 'draft_meta_info.json'
        main_file.write_text(json.dumps(data), encoding='utf-8')
        meta.write_text(json.dumps({'draft_id': 'install-test'}), encoding='utf-8')
        orig = main_file.read_bytes(), meta.read_bytes()
        plan = workspace / 'plan.json'
        plan.write_text(json.dumps({'edits': [
            {'op': 'subtitle', 'segment': 'seg1', 'old': old, 'text': new},
            {'op': 'insert_subtitle', 'segment': 'seg1', 'old': new,
             'text': '就在这里', 'frames': [33, 60]}]}), encoding='utf-8')

        def cli_run(op, *extra):
            cmd = [sys.executable, '-B', '-X', 'utf8', cli, op, '--draft', draft]
            if op != 'inspect':
                cmd.extend(['--job', job])
            result = subprocess.run([*cmd, *extra], capture_output=True, encoding='utf-8',
                                    timeout=45, cwd=workspace,
                                    env=dict(os.environ, LOCALAPPDATA=str(workspace)))
            check(result.returncode == 0, f'{op} 失败\n{result.stderr.strip()}')
            return json.loads(result.stdout)

        before = cli_run('inspect', '--start', '0')
        cli_run('prepare')
        review = cli_run('stage', '--plan', plan)['review']
        check(main_file.read_bytes() == orig[0], '预览阶段不应改动原文')
        check(cli_run('apply', '--review', review).get('verified'), '写入验证失败')
        edited = cli_run('inspect', '--start', '0')
        check([s['value'] for s in edited['tracks'][0]['segments']] == [new, '就在这里'], '字幕回读失败')
        check(cli_run('restore', '--review', review).get('verified'), '恢复验证失败')
        check(orig == (main_file.read_bytes(), meta.read_bytes())
              and before == cli_run('inspect', '--start', '0'), '还原后内容不一致')
    print('基础功能通过。临时草稿读写、预览、字幕修改与新增、恢复均已验证。')
    print('替换素材所需的 ffprobe', '已找到' if shutil.which('ffprobe') else '未安装或不在 PATH')
    print('本次未访问真实草稿。新建与特效扩展请另运行 mate.py doctor。')


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as exc:
        sys.exit(str(exc))
