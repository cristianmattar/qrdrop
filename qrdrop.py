#!/usr/bin/env python3
"""Troca arquivos entre o celular e este PC pelo navegador, via QR code.

Versão: 1.0.0

Uso: qrdrop [porta]   (padrão: 8765)
Pasta usada: ~/Downloads/Compartilhar
"""
import html
import os
import secrets
import shutil
import socket
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PASTA = Path.home() / "Downloads" / "Compartilhar"
PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
TOKEN = secrets.token_urlsafe(6)
BASE = f"/{TOKEN}/"


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()


def nome_seguro(nome):
    nome = os.path.basename(nome.replace("\\", "/")).strip()
    nome = "".join(c for c in nome if c.isprintable() and c not in '<>:"|?*')
    if nome in ("", ".", ".."):
        nome = "arquivo"
    destino = PASTA / nome
    base, ext = os.path.splitext(nome)
    n = 1
    while destino.exists():
        destino = PASTA / f"{base} ({n}){ext}"
        n += 1
    return destino


def tamanho(b):
    for u in ("B", "KB", "MB", "GB"):
        if b < 1024 or u == "GB":
            return f"{b:.0f} {u}" if u == "B" else f"{b:.1f} {u}"
        b /= 1024


PAGINA = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Compartilhar com o PC</title>
<style>
body{font-family:system-ui,sans-serif;max-width:560px;margin:0 auto;padding:20px;background:#f6f7f9;color:#1d2330}
h1{font-size:1.3rem}h2{font-size:1.05rem;margin-top:28px}
.card{background:#fff;border-radius:12px;padding:16px;box-shadow:0 1px 3px #0002}
label.btn{display:block;text-align:center;background:#2563eb;color:#fff;padding:14px;border-radius:10px;font-weight:600;cursor:pointer}
input[type=file]{display:none}
textarea{display:block;width:100%;box-sizing:border-box;margin-top:12px;padding:12px;border:2px dashed #b8c2d6;border-radius:10px;font:inherit;resize:none;background:#fafbfd}
#status{margin-top:12px;font-size:.95rem}
progress{width:100%;height:10px}
ul{list-style:none;padding:0;margin:0}
li{padding:10px 0;border-bottom:1px solid #eee;display:flex;justify-content:space-between;gap:8px}
li:last-child{border:none}
a{color:#2563eb;word-break:break-all}
.muted{color:#667;font-size:.9rem}
</style></head><body>
<h1>Compartilhar com o PC</h1>
<div class="card">
<label class="btn">Enviar arquivos para o PC<input id="f" type="file" multiple></label>
<textarea id="colar" rows="2" placeholder="Para colar uma imagem ou um texto copiado, toque e segure aqui e escolha Colar."></textarea>
<div id="status" class="muted">Os arquivos enviados são salvos na pasta Downloads/Compartilhar do PC.</div>
</div>
<h2>Arquivos disponíveis no PC</h2>
<div class="card">__LISTA__</div>
<script>
const f=document.getElementById('f'),st=document.getElementById('status');
const carimbo=()=>new Date().toISOString().slice(0,19).replace(/[-:]/g,'').replace('T','-');
const colar=document.getElementById('colar');
colar.addEventListener('paste',e=>{
  e.preventDefault();colar.blur();
  const dt=e.clipboardData;let files=[...dt.files];
  if(!files.length)files=[...dt.items].filter(i=>i.kind==='file').map(i=>i.getAsFile()).filter(Boolean);
  files=files.map((file,i)=>{
    if(file.name&&!/^image\\.\\w+$/i.test(file.name))return file;
    const ext=(file.type.split('/')[1]||'bin').replace('jpeg','jpg');
    return new File([file],`colado-${carimbo()}${files.length>1?'-'+(i+1):''}.${ext}`,{type:file.type});
  });
  if(!files.length){
    const texto=dt.getData('text/plain');
    if(!texto){st.textContent='A área de transferência não contém uma imagem nem um texto que possa ser enviado.';return;}
    files=[new File([texto],`texto-${carimbo()}.txt`,{type:'text/plain'})];
  }
  enviar(files);
});
f.onchange=()=>enviar([...f.files]);
async function enviar(files){
  for(let i=0;i<files.length;i++){
    const file=files[i];
    st.innerHTML=`Enviando ${i+1} de ${files.length}: ${file.name}<br><progress id="p" max="100" value="0"></progress>`;
    const ok=await new Promise(res=>{
      const x=new XMLHttpRequest();
      x.open('PUT','upload?nome='+encodeURIComponent(file.name));
      x.upload.onprogress=e=>{if(e.lengthComputable)document.getElementById('p').value=e.loaded/e.total*100};
      x.onload=()=>res(x.status===200);x.onerror=()=>res(false);x.send(file);
    });
    if(!ok){st.textContent=`Não foi possível enviar o arquivo ${file.name}. Verifique se o celular continua na mesma rede Wi-Fi do PC e tente novamente.`;return;}
  }
  st.textContent=files.length===1?'O arquivo foi enviado com sucesso.':`Os ${files.length} arquivos foram enviados com sucesso.`;
  setTimeout(()=>location.reload(),1200);
};
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _responder(self, corpo, tipo="text/html; charset=utf-8", status=200):
        dados = corpo.encode() if isinstance(corpo, str) else corpo
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(dados)

    def _caminho(self):
        p = urllib.parse.urlparse(self.path)
        if not p.path.startswith(BASE):
            return None, None
        return p.path[len(BASE):], urllib.parse.parse_qs(p.query)

    def do_GET(self):
        rota, _ = self._caminho()
        if rota is None:
            return self._responder("Endereço não encontrado.", "text/plain; charset=utf-8", 404)
        if rota == "":
            arquivos = sorted((a for a in PASTA.iterdir() if a.is_file()),
                              key=lambda a: a.stat().st_mtime, reverse=True)
            if arquivos:
                itens = "".join(
                    f'<li><a href="d/{urllib.parse.quote(a.name)}">{html.escape(a.name)}</a>'
                    f'<span class="muted">{tamanho(a.stat().st_size)}</span></li>' for a in arquivos)
                lista = f"<ul>{itens}</ul>"
            else:
                lista = ('<p class="muted">Nenhum arquivo disponível. Para enviar um arquivo do PC para o '
                         'celular, coloque-o na pasta Downloads/Compartilhar e atualize esta página.</p>')
            return self._responder(PAGINA.replace("__LISTA__", lista))
        if rota.startswith("d/"):
            nome = urllib.parse.unquote(rota[2:])
            alvo = (PASTA / nome).resolve()
            if alvo.parent != PASTA.resolve() or not alvo.is_file():
                return self._responder("Arquivo não encontrado.", "text/plain; charset=utf-8", 404)
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(alvo.stat().st_size))
            self.send_header("Content-Disposition",
                             f"attachment; filename*=UTF-8''{urllib.parse.quote(alvo.name)}")
            self.end_headers()
            with open(alvo, "rb") as fh:
                shutil.copyfileobj(fh, self.wfile)
            return
        self._responder("Endereço não encontrado.", "text/plain; charset=utf-8", 404)

    def do_PUT(self):
        rota, query = self._caminho()
        if rota != "upload":
            return self._responder("Endereço não encontrado.", "text/plain; charset=utf-8", 404)
        restante = int(self.headers.get("Content-Length", 0))
        destino = nome_seguro(query.get("nome", ["arquivo"])[0])
        temp = destino.with_name(destino.name + ".parcial")
        try:
            with open(temp, "wb") as fh:
                while restante > 0:
                    bloco = self.rfile.read(min(restante, 1 << 20))
                    if not bloco:
                        raise ConnectionError
                    fh.write(bloco)
                    restante -= len(bloco)
            temp.rename(destino)
        except Exception:
            temp.unlink(missing_ok=True)
            return self._responder("Falha no envio.", "text/plain; charset=utf-8", 500)
        print(f"Recebido: {destino.name}", flush=True)
        self._responder("ok", "text/plain; charset=utf-8")

    def log_message(self, *args):
        pass


def main():
    PASTA.mkdir(parents=True, exist_ok=True)
    try:
        servidor = ThreadingHTTPServer(("0.0.0.0", PORTA), Handler)
    except OSError:
        sys.exit(f"A porta {PORTA} já está em uso. Feche o outro programa ou informe outra porta: qrdrop 8766")
    url = f"http://{ip_local()}:{PORTA}{BASE}"
    print("\nAponte a câmera do celular para o QR code abaixo. O celular precisa estar na mesma rede Wi-Fi do PC.\n")
    subprocess.run(["qrencode", "-t", "ansiutf8", "-m", "2", url])
    print(f"\nEndereço: {url}")
    print(f"Pasta: {PASTA}")
    print(f"Se o celular não abrir a página, libere a porta no firewall: sudo ufw allow {PORTA}/tcp")
    print("Para encerrar, pressione Ctrl+C.\n", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nCompartilhamento encerrado.")


if __name__ == "__main__":
    main()
