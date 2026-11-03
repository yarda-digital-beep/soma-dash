#!/usr/bin/env python3
"""Monta index.html a partir de template.html + data.json + brmap.json + metas.json + logo.webp.

Se a variável de ambiente DASHBOARD_USUARIOS estiver definida (uma linha "usuario:senha" por pessoa),
os dados e as metas são comprimidos e criptografados (AES-256-GCM). A página pede usuário e senha e
só então descriptografa os dados no navegador. Sem a variável, gera a versão aberta (uso local).
"""
import base64, gzip, hashlib, json, os, sys

d = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: open(os.path.join(d, f), encoding="utf-8").read()
b64 = lambda b: base64.b64encode(b).decode()
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(d, "index.html")
goals = rd("metas.json") if os.path.exists(os.path.join(d, "metas.json")) else "{}"
data = rd("data.json")
ITER = 310_000

LOGIN_HTML = """<div id="login"><form id="loginForm" autocomplete="on">
  <img src="/*__LOGO__*/" alt="Soma" style="filter:none">
  <h2>Dashboard Comercial</h2>
  <label>Usuário<input id="lgUser" name="username" autocomplete="username" required></label>
  <label>Senha<input id="lgPass" name="password" type="password" autocomplete="current-password" required></label>
  <div class="err" id="lgErr"></div>
  <button class="btn pri" type="submit" id="lgBtn">Entrar</button>
</form></div>"""

LOGIN_JS = r"""<script>
(function(){
  const E = window.__ENC__, enc = new TextEncoder(), sub = crypto.subtle;
  const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2,'0')).join('');
  const ss = {get(k){try{return sessionStorage.getItem(k)}catch(e){return null}}, set(k,v){try{sessionStorage.setItem(k,v)}catch(e){}}, del(k){try{sessionStorage.removeItem(k)}catch(e){}}};
  document.body.classList.add('locked');
  async function openData(rawKey){
    const k = await sub.importKey('raw', rawKey, 'AES-GCM', false, ['decrypt']);
    const gz = await sub.decrypt({name:'AES-GCM', iv: unb64(E.iv)}, k, unb64(E.ct));
    const txt = await new Response(new Blob([gz]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
    const p = JSON.parse(txt);
    window.__DATA__ = p.data; window.__GOALS__ = p.goals;
    document.body.classList.remove('locked');
    const s = document.createElement('script'); s.textContent = document.getElementById('app').textContent; document.body.appendChild(s);
    const hdr = document.querySelector('header');
    if (hdr && !document.getElementById('logoutBtn')) { const b = document.createElement('button'); b.id='logoutBtn'; b.className='themebtn'; b.textContent='Sair'; b.onclick=()=>{ss.del('somaK'); location.reload();}; hdr.appendChild(b); }
  }
  async function login(user, pass){
    const uh = hex(await sub.digest('SHA-256', enc.encode(user.trim().toLowerCase())));
    const u = E.users.find(x => x.u === uh); if (!u) throw new Error('auth');
    const base = await sub.importKey('raw', enc.encode(pass), 'PBKDF2', false, ['deriveKey']);
    const kek = await sub.deriveKey({name:'PBKDF2', salt: unb64(u.s), iterations: E.iter, hash:'SHA-256'}, base, {name:'AES-GCM', length:256}, false, ['decrypt']);
    let raw; try { raw = new Uint8Array(await sub.decrypt({name:'AES-GCM', iv: unb64(u.iv)}, kek, unb64(u.k))); } catch(e) { throw new Error('auth'); }
    await openData(raw);
    ss.set('somaK', btoa(String.fromCharCode(...raw)));
  }
  const saved = ss.get('somaK');
  if (saved) openData(unb64(saved)).catch(() => ss.del('somaK'));
  document.getElementById('loginForm').addEventListener('submit', async ev => {
    ev.preventDefault(); const btn = document.getElementById('lgBtn'), err = document.getElementById('lgErr');
    btn.disabled = true; btn.textContent = 'Verificando…'; err.textContent = '';
    try { await login(document.getElementById('lgUser').value, document.getElementById('lgPass').value); }
    catch(e) { err.textContent = e.message === 'auth' ? 'Usuário ou senha inválidos.' : 'Não foi possível abrir os dados neste navegador.'; }
    btn.disabled = false; btn.textContent = 'Entrar';
  });
})();
</script>"""


def encrypted_boot(users_spec):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    users = []
    for line in users_spec.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        user, _, pw = line.partition(":")
        if not user or not pw:
            sys.exit("DASHBOARD_USUARIOS: use uma linha 'usuario:senha' por pessoa")
        users.append((user.strip().lower(), pw))
    if not users:
        sys.exit("DASHBOARD_USUARIOS está vazio")
    key = AESGCM.generate_key(bit_length=256)
    payload = gzip.compress(json.dumps({"data": json.loads(data), "goals": json.loads(goals)},
                                       ensure_ascii=False, separators=(",", ":")).encode(), 9)
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, payload, None)
    entries = []
    for user, pw in users:
        salt, wiv = os.urandom(16), os.urandom(12)
        kek = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())
        entries.append({"u": hashlib.sha256(user.encode()).hexdigest(), "s": b64(salt), "iv": b64(wiv),
                        "k": b64(AESGCM(kek).encrypt(wiv, key, None))})
    enc = {"iter": ITER, "iv": b64(iv), "ct": b64(ct), "users": entries}
    return LOGIN_HTML + "\n<script>window.__ENC__=" + json.dumps(enc, separators=(",", ":")) + ";</script>\n" + LOGIN_JS, "text/plain"


users_spec = os.environ.get("DASHBOARD_USUARIOS", "")
if users_spec.strip():
    boot, apptype = encrypted_boot(users_spec)
else:
    boot = "<script>window.__DATA__=" + data.replace("</", "<\\/") + ";window.__GOALS__=" + goals + ";</script>"
    apptype = "text/javascript"

logo = "data:image/webp;base64," + b64(open(os.path.join(d, "logo.webp"), "rb").read())
html = (rd("template.html").replace("/*__BOOT__*/", boot).replace("/*__APPTYPE__*/", apptype)
        .replace("/*__MAP__*/null", rd("brmap.json")).replace("/*__LOGO__*/", logo))
open(out, "w", encoding="utf-8").write(html)
print("ok", out, len(html), "(protegido por senha)" if users_spec.strip() else "(aberto)")
