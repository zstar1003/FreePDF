"""Exercise a genuinely stalled child process, not a mocked timeout callback."""
from pathlib import Path
import subprocess
import sys


def stalled_worker(job, events, cancellation):
    import shutil
    from utils.incremental_translation import checkpoint_paths
    partial, _ = checkpoint_paths(job['input_file'])
    shutil.copyfile(job['input_file'], partial)
    previews=Path(job['preview_dir']);previews.mkdir(parents=True, exist_ok=True)
    with (previews/'attempts').open('a') as attempts:
        attempts.write('x')
    snapshot=previews/'snapshot.pdf';shutil.copyfile(partial,snapshot)
    events.put({'type':'document','total':2,'document_pages':2,'completed':1})
    events.put({'type':'checkpoint','path':str(partial),'preview_path':str(snapshot),'completed':1,'total':2,'document_pages':2,'completed_pages':[0]})
    events.put({'type':'request_started','active':1,'finished':1,'failed':0})
    # Simulate a blocked third-party client that cannot poll cancellation.
    import time
    time.sleep(20)


def recovering_worker(job, events, cancellation):
    previews = Path(job['preview_dir'])
    if not (previews/'attempts').exists():
        stalled_worker(job, events, cancellation)
        return
    events.put({'type': 'completed', 'path': job['input_file'], 'completed': 2, 'total': 2})


def cooling_worker(job, events, cancellation):
    import time
    events.put({'type':'document','total':2,'document_pages':2,'completed':1})
    events.put({'type':'request_started','active':2,'finished':1,'failed':0})
    events.put({'type':'retry_wait', 'retry_at':time.monotonic()+.9, 'retry_number':1,
                'retry_limit':4, 'retry_reason':'翻译服务限流', 'active':1,'finished':1,'failed':1})
    time.sleep(.9)
    events.put({'type':'request_started','active':2,'finished':1,'failed':1})
    events.put({'type':'completed','path':job['input_file'],'completed':2,'total':2})


def exercise(directory):
    import os, pymupdf, time
    from unittest.mock import patch
    import core.translation as core
    pdf=directory/'source.pdf'
    with pymupdf.open() as doc:
        doc.new_page();doc.new_page();doc.save(pdf)
    os.environ['FREEPDF_DATA_DIR']=str(directory/'data')
    thread=core.TranslationThread(str(pdf))
    thread.logger.set_timeout(api_timeout=.35)
    failures=[];partial=[];successes=[];waits=[]
    thread.translation_failed.connect(failures.append)
    thread.translation_partial.connect(partial.append)
    thread.translation_completed.connect(successes.append)
    thread.logger.state_updated.connect(lambda state: waits.append(state) if state.get('retry_at') else None)
    start=time.monotonic()
    scenario = sys.argv[2]
    worker = {'recover': recovering_worker, 'cooldown': cooling_worker}.get(scenario, stalled_worker)
    if scenario == 'cancel':
        thread.logger.state_updated.connect(lambda state: thread.stop() if state.get('retry_at') else None)
    with patch.object(core,'translation_process',worker), patch.object(core, 'retry_delay', return_value=30 if scenario=='cancel' else .05):
        thread.run()
    assert time.monotonic()-start<12
    assert waits and all(state['status']=='running' and state['completed']==1 for state in waits)
    if scenario != 'cooldown':
        assert partial and Path(partial[0]['path']).exists()
    assert thread._process is None
    if scenario in ('recover','cooldown'):
        assert successes==[str(pdf)] and failures==[]
        assert thread.logger.get_state()['status']=='completed'
        assert not thread.logger.get_state().get('retry_at')
        return
    if scenario == 'cancel':
        assert failures[0].startswith('翻译已停止')
    assert thread.logger.get_state()['timed_out'] == (scenario == 'stall')
    assert (Path(thread._job['preview_dir'])/'attempts').read_text()==('x' if scenario=='cancel' else 'xxx')
    assert failures and '已保存 1 页译文' in failures[0],failures
    assert thread.logger.get_state()['status']=='partial'
    with pymupdf.open(partial[0]['path']) as doc:assert doc.page_count==2


def test_stalled_process_is_stopped_and_saved_output_survives(tmp_path):
    result=subprocess.run([sys.executable,str(Path(__file__).resolve()),str(tmp_path),'stall'],capture_output=True,text=True,timeout=20)
    assert result.returncode==0,result.stdout+result.stderr


def test_stalled_request_recovers_without_showing_a_failure(tmp_path):
    result=subprocess.run([sys.executable,str(Path(__file__).resolve()),str(tmp_path),'recover'],capture_output=True,text=True,timeout=20)
    assert result.returncode==0,result.stdout+result.stderr


def test_planned_wait_with_other_active_requests_does_not_hit_watchdog(tmp_path):
    result=subprocess.run([sys.executable,str(Path(__file__).resolve()),str(tmp_path),'cooldown'],capture_output=True,text=True,timeout=20)
    assert result.returncode==0,result.stdout+result.stderr


def test_stop_during_recovery_never_launches_another_worker(tmp_path):
    result=subprocess.run([sys.executable,str(Path(__file__).resolve()),str(tmp_path),'cancel'],capture_output=True,text=True,timeout=20)
    assert result.returncode==0,result.stdout+result.stderr


if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    exercise(Path(sys.argv[1]))
