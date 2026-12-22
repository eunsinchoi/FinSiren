#!/bin/sh
set -eu

cd "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
project_dir=$PWD
python="$project_dir/venv/bin/python"
vite="$project_dir/frontend/node_modules/vite/bin/vite.js"

if [ ! -x "$python" ]; then
    printf '%s\n' 'venv/bin/python을 찾을 수 없습니다.' >&2
    exit 1
fi
if ! command -v node >/dev/null 2>&1 || [ ! -f "$vite" ]; then
    printf '%s\n' 'Node.js와 프론트엔드 의존성이 필요합니다. frontend에서 npm ci를 실행하세요.' >&2
    exit 1
fi

django_pid=
vue_pid=
cleanup() {
    for pid in $django_pid $vue_pid; do
        kill "$pid" 2>/dev/null || :
    done
    wait
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

"$python" backend/manage.py runserver 127.0.0.1:8000 --noreload &
django_pid=$!
(
    cd frontend
    exec node "$vite" --host 127.0.0.1 --port 5173 --strictPort
) &
vue_pid=$!

printf '%s\n' 'FinSiren 접속 주소  http://127.0.0.1:5173/' 'Ctrl+C를 누르면 서버를 종료합니다.'

while kill -0 "$django_pid" "$vue_pid" 2>/dev/null; do
    sleep 1
done

printf '%s\n' '서버 하나가 종료되어 나머지 서버도 종료합니다. 위 로그를 확인하세요.' >&2
exit 1
