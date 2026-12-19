"""Pack an offline rehearsal copy with the most recently computed results."""
from pathlib import Path
import re,json
root = Path(__file__).resolve().parent
dist = root/'dist'
result=(root/'storage/study.json').read_text(encoding='utf-8')
data = json.dumps(json.loads(result),ensure_ascii=False).replace('<',r'\u003c')
js=next((dist/'assets').glob('*.js')).read_text(encoding='utf-8')
css=next((dist/'assets').glob('*.css')).read_text(encoding='utf-8')
html=(dist/'index.html').read_text(encoding='utf-8')
html=re.sub('<script[^>]*></script>|<link rel="stylesheet"[^>]*>','',html)
html=html.replace('</head>','<style>'+css+'</style></head>')
html=html.replace('</body>','<script>if (location.protocol === "file:") window.RETURN30='+data+'</script><script type="module">'+js+'</script></body>')
(root/'Practice.html').write_text(html,encoding='utf-8')
