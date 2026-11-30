#!/usr/bin/env bash
set -euo pipefail

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
venv_dir="$script_dir/.venv"

usage() {
  cat <<'EOF'
Usage:
  ./pool.sh install                         Install runtime dependencies in .venv
  ./pool.sh validate <specs>               Validate query specifications
  ./pool.sh stats <specs> <data-dir>        Print statistics without creating files
  ./pool.sh build <specs> <data-dir> --out <directory>
                                            Generate query packages
  ./pool.sh bundle [archive.tar.gz]        Export the executable tool without data

Set PYTHON=python3.12 (or another Python 3.11+) before install if needed.
EOF
}

need_venv() {
  if [[ ! -x "$venv_dir/bin/python" ]]; then
    echo "Missing local environment. Run: ./pool.sh install" >&2
    exit 1
  fi
}

command_name=${1:-help}
if (( $# > 0 )); then shift; fi

case "$command_name" in
  install)
    (( $# == 0 )) || { usage >&2; exit 2; }
    python_bin=${PYTHON:-python3}
    command -v "$python_bin" >/dev/null || { echo "Python not found: $python_bin" >&2; exit 1; }
    "$python_bin" -c 'import sys; raise SystemExit(sys.version_info < (3, 11))' || {
      echo "Python 3.11 or newer is required" >&2
      exit 1
    }
    "$python_bin" -m venv "$venv_dir"
    "$venv_dir/bin/python" -m pip install -r "$script_dir/requirements.txt"
    echo "Ready. Use ./pool.sh validate, ./pool.sh stats, or ./pool.sh build."
    ;;
  validate)
    (( $# == 1 )) || { usage >&2; exit 2; }
    need_venv
    exec "$venv_dir/bin/python" "$script_dir/prepare_pool.py" validate "$1"
    ;;
  stats)
    (( $# == 2 )) || { usage >&2; exit 2; }
    need_venv
    exec "$venv_dir/bin/python" "$script_dir/prepare_pool.py" stats "$1" "$2"
    ;;
  build)
    if (( $# == 4 )) && [[ "$3" == "--out" ]]; then
      output_dir=$4
    elif (( $# == 3 )); then
      output_dir=$3
    else
      usage >&2
      exit 2
    fi
    need_venv
    exec "$venv_dir/bin/python" "$script_dir/prepare_pool.py" build "$1" "$2" --out "$output_dir"
    ;;
  bundle)
    (( $# <= 1 )) || { usage >&2; exit 2; }
    archive=${1:-query-pool-generator.tar.gz}
    mkdir -p "$(dirname "$archive")"
    tar -czf "$archive" -C "$script_dir" pool.sh prepare_pool.py query.schema.json requirements.txt README.md student_manual.pdf examples
    echo "Created $archive"
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac
