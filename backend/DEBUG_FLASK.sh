#!/bin/bash
cd "/home/oezios/Documents/Sistema Sol Maior/backend"
source ../.venv/bin/activate
export FLASK_APP=solmaior_backend
export FLASK_DEBUG=1
python3 -c "import solmaior_backend; print('Import OK!')" || echo "Import failed"
flask run --debug --host=0.0.0.0
