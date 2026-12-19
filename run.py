"""Local Return30 web application. Only the packaged dataset is processed."""
import argparse
import os
import threading
import webbrowser
from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=None)

@app.get('/')
def home():
    # Use the newest local Vite build when available. A clean checkout
    # includes the same React application in a self-contained HTML file.
    if (ROOT/'dist'/'index.html').is_file():
        return send_from_directory(ROOT/'dist', 'index.html',max_age=0)
    return send_from_directory(ROOT, 'Practice.html', max_age=0)

@app.get('/assets/<path:name>')
def asset(name):
    return send_from_directory(ROOT/'dist'/'assets',name)

@app.get('/api/aat')
def result():
    return send_from_directory(ROOT/'storage','study.json',max_age=0)

@app.post('/api/aat/run')
def recalculate():
    from pipeline import run
    return jsonify(run())

if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--check',action='store_true')
    args.add_argument('--no-browser',action='store_true')
    args.add_argument('--port',type=int,default=5050)
    opts = args.parse_args()
    print('Return30  |  Analysing the public UCI sample…',flush=True)
    from pipeline import run
    result_set = run()
    print("Study ready. {:,} visits, {} rules, five groups.".format(result_set['n'],len(result_set['mining']['rules'])))
    if not opts.check:
        url = 'http://127.0.0.1:'+str(opts.port)+'/'
        with make_server('127.0.0.1',opts.port,app,threaded=True) as server:
            print(f'Open {url} and leave this window open. Press Control+C to stop Return30.',flush=True)
            if not opts.no_browser:
                threading.Timer(.3, webbrowser.open, args=[url]).start()
            try: server.serve_forever()
            except KeyboardInterrupt: print('Return30 stopped.')
