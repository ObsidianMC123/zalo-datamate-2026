"""15/11/2026: xem trang thai 1 run GitHub Actions gon (khong vuong escaping cmd).
  py -X utf8 tools\\s152_ci_status.py <run_id>
"""
import json, subprocess, sys
rid = sys.argv[1]
j = json.loads(subprocess.run(['gh', 'run', 'view', rid, '--json', 'status,conclusion,jobs'], capture_output=True, text=True, encoding='utf-8').stdout)
print('RUN', j['status'], j.get('conclusion'))
for job in j['jobs']:
    cur = [s['name'][:40] for s in job['steps'] if s['status'] == 'in_progress']
    bad = [s['name'][:40] for s in job['steps'] if s.get('conclusion') == 'failure']
    dur = ''
    if job.get('startedAt') and job.get('completedAt') and job['status'] == 'completed':
        from datetime import datetime
        f = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00'))
        dur = f"{(f(job['completedAt']) - f(job['startedAt'])).total_seconds() / 60:.1f}ph"
    print(f"{job['name']:10s} {job['status']:11s} {job.get('conclusion') or '':8s} {dur:7s} now={cur} fail={bad} id={job['databaseId']}")
