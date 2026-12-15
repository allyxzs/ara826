"""web.py — UI-objeto do ARA 826: o PALCO ITALIANO visto da plateia.

Arco do proscênio dourado, cortina vermelha com pregas nas coxias e
bandô no topo, refletores com feixes de luz, ribalta de lâmpadas na
boca de cena, tábuas do palco e os atores (silhuetas com o nome)
entrando conforme a cena escolhida. A mesa de direção fica no fosso
da orquestra, embaixo. HTML/CSS/JS inline, sem CDN.
"""

from .core import TEXTO_DEMO


def pagina_html():
    texto = TEXTO_DEMO.replace("&", "&amp;").replace("<", "&lt;")
    return """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 826 · Teatro — o palco italiano</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: #12060b; color: #f3d9a4;
         font-family: Georgia, "Times New Roman", serif; }
  .sala { max-width: 1120px; margin: 0 auto; padding: 18px 16px 36px; }
  header { text-align: center; }
  h1 { margin: 0; font-size: 32px; letter-spacing: .16em; font-variant: small-caps; color: #f7e3b0; }
  .slogan { margin: 4px 0 14px; font-style: italic; color: #c9a86a; }

  /* --- arco do proscênio --- */
  .proscenio {
    border: 14px solid transparent; border-radius: 220px 220px 10px 10px / 130px 130px 10px 10px;
    background:
      linear-gradient(#1d0f14, #1d0f14) padding-box,
      repeating-linear-gradient(45deg, #b8860b 0 14px, #8a5a17 14px 28px, #d9a441 28px 42px) border-box;
    box-shadow: 0 24px 50px rgba(0,0,0,.7), inset 0 0 90px rgba(0,0,0,.75);
    overflow: hidden; position: relative;
  }
  .bando {
    height: 74px; position: relative; z-index: 3;
    background: repeating-linear-gradient(90deg, #6d0f2b 0 26px, #a4133c 26px 44px, #59091f 44px 70px);
    border-bottom: 6px solid #d9a441;
    border-radius: 0 0 50% 50% / 0 0 34px 34px;
    box-shadow: 0 14px 24px rgba(0,0,0,.55);
  }
  .palco { display: grid; grid-template-columns: 118px 1fr 118px; min-height: 400px; position: relative; }
  .coxias {
    background: repeating-linear-gradient(90deg, #59091f 0 16px, #a4133c 16px 30px, #6d0f2b 30px 46px);
    box-shadow: inset -18px 0 30px rgba(0,0,0,.6);
  }
  .coxias.direita { box-shadow: inset 18px 0 30px rgba(0,0,0,.6); }
  .cena {
    position: relative; overflow: hidden;
    background:
      radial-gradient(ellipse 460px 300px at 50% 18%, rgba(255,209,102,.28), transparent 65%),
      linear-gradient(#2b1830 0 62%, #4a2f1b 62% 100%);
  }
  .feixe { position: absolute; top: -10px; width: 190px; height: 330px; z-index: 1;
    background: linear-gradient(rgba(255,230,160,.34), rgba(255,230,160,0));
    clip-path: polygon(44% 0, 56% 0, 100% 100%, 0 100%); transition: opacity .4s; }
  .feixe.esq { left: 6%; transform: rotate(9deg); }
  .feixe.dir { right: 6%; transform: rotate(-9deg); }
  .feixe.apagado { opacity: .06; }
  .tabuas { position: absolute; left: 0; right: 0; bottom: 0; height: 38%;
    background: repeating-linear-gradient(90deg, #5a3a1e 0 64px, #4a2f1b 64px 128px);
    transform: perspective(300px) rotateX(38deg); transform-origin: bottom; opacity: .85; }
  .cenario { position: relative; z-index: 2; text-align: center; padding: 26px 18px 0; }
  .cenario .rotulo { font-variant: small-caps; letter-spacing: .14em; color: #ffd166; font-size: 15px; }
  .cenario .titulo-cena { font-size: 30px; margin: 4px 0 2px; color: #fff3d6; text-shadow: 0 3px 10px rgba(0,0,0,.6); }
  .cenario .cue-atual { font-style: italic; color: #e8cf9a; min-height: 22px; }
  .atores { position: relative; z-index: 2; display: flex; justify-content: center; gap: 54px;
            align-items: flex-end; min-height: 196px; padding-bottom: 34px; }
  .ator { text-align: center; animation: entra .7s ease both; }
  @keyframes entra { from { opacity: 0; transform: translateY(16px); } to { opacity: 1; transform: none; } }
  .ator .cabeca { width: 44px; height: 44px; margin: 0 auto; border-radius: 50%;
    background: radial-gradient(circle at 38% 32%, #f7e3b0, #c9a86a); box-shadow: 0 0 22px rgba(255,209,102,.55); }
  .ator .corpo { width: 74px; height: 104px; margin: 4px auto 0;
    border-radius: 36px 36px 8px 8px; box-shadow: inset 0 -18px 24px rgba(0,0,0,.45); }
  .ator .nome { margin-top: 8px; font-variant: small-caps; letter-spacing: .12em; color: #fff3d6;
    text-shadow: 0 2px 6px rgba(0,0,0,.8); }
  .ribalta { display: flex; justify-content: space-around; padding: 10px 30px 12px;
    background: linear-gradient(#241016, #12060b); }
  .ribalta i { width: 15px; height: 15px; border-radius: 50%; display: block;
    background: radial-gradient(circle at 40% 35%, #fff6d8, #ffd166 55%, #b8860b);
    box-shadow: 0 0 16px 5px rgba(255,209,102,.65); animation: pisca 2.6s ease-in-out infinite; }
  .ribalta i:nth-child(even) { animation-delay: 1.3s; }
  @keyframes pisca { 0%,100% { filter: brightness(1); } 50% { filter: brightness(1.35); } }

  /* --- fosso da orquestra: mesa de direção --- */
  .fosso { margin-top: 20px; background: #1d0f14; border: 1px solid #6d4a1f; border-radius: 10px;
           padding: 16px 18px; box-shadow: inset 0 0 40px rgba(0,0,0,.6); }
  .fosso h2 { margin: 0 0 10px; font-variant: small-caps; letter-spacing: .12em; font-size: 19px; color: #ffd166; }
  .controles { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
  button {
    font-family: Georgia, serif; font-variant: small-caps; letter-spacing: .06em; cursor: pointer;
    color: #2b1608; border: 0; border-radius: 20px; padding: 10px 18px; font-size: 15px;
    background: linear-gradient(#f3d9a4, #c9a86a); box-shadow: 0 3px 8px rgba(0,0,0,.5);
  }
  button:hover { filter: brightness(1.1); }
  button.cena-btn.ativa { background: linear-gradient(#ffd166, #b8860b); outline: 2px solid #fff3d6; }
  select, input[type="date"] { font-family: Georgia, serif; font-size: 15px; padding: 8px 10px;
    border-radius: 6px; border: 1px solid #6d4a1f; background: #fff8e6; color: #2b1608; }
  textarea { width: 100%; min-height: 210px; margin-top: 12px; border-radius: 6px;
    border: 1px solid #6d4a1f; background: #fff8e6; color: #2b1608;
    font-family: "Courier New", monospace; font-size: 14px; line-height: 1.45; padding: 12px; }
  .saida { margin-top: 14px; line-height: 1.55; }
  .saida table { border-collapse: collapse; margin: 8px 0; }
  .saida td, .saida th { border: 1px solid #6d4a1f; padding: 5px 12px; text-align: left; }
  .saida th { color: #ffd166; font-variant: small-caps; }
  .erro { color: #ff9d9d; }
  footer { text-align: center; margin-top: 22px; color: #c9a86a; font-style: italic; font-size: 14px; }
  code { background: rgba(255,255,255,.08); padding: 1px 6px; border-radius: 3px; }
  @media (max-width: 720px) { .palco { grid-template-columns: 44px 1fr 44px; } .atores { gap: 22px; } }
</style>
</head>
<body>
<div class="sala">
  <header>
    <h1>ARA 826 · Teatro</h1>
    <p class="slogan">dramaturgia, direção e produção de peças — da plateia, sem sair da máquina</p>
  </header>

  <div class="proscenio">
    <div class="bando"></div>
    <div class="palco">
      <div class="coxias"></div>
      <div class="cena">
        <div class="feixe esq" id="feixe-esq"></div>
        <div class="feixe dir" id="feixe-dir"></div>
        <div class="tabuas"></div>
        <div class="cenario">
          <div class="rotulo" id="rotulo-cena">Ato I · Cena 1</div>
          <div class="titulo-cena" id="titulo-cena">A bilheteria</div>
          <div class="cue-atual" id="cue-atual">LX1 — meia-luz âmbar sobre a bilheteria</div>
        </div>
        <div class="atores" id="atores"></div>
      </div>
      <div class="coxias direita"></div>
    </div>
    <div class="ribalta" aria-hidden="true">
      <i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i>
    </div>
  </div>

  <section class="fosso">
    <h2>Mesa de direção (fosso da orquestra)</h2>
    <div class="controles" id="botoes-cena"></div>
    <div class="controles" style="margin-top:12px">
      <button id="btn-analisar">Analisar texto</button>
      <label>Estreia <input type="date" id="estreia" value="2026-12-20"></label>
      <button id="btn-ensaios">Cronograma de ensaios</button>
      <button id="btn-ficha">Ficha de produção</button>
      <button id="btn-luz">Apagar/acender refletores</button>
    </div>
    <textarea id="texto" aria-label="Texto teatral">__TEXTO__</textarea>
    <div class="saida" id="saida" aria-live="polite">
      A peça demo <em>A Última Sessão</em> já está no palco — troque de cena nos botões
      ou analise o texto para ver elenco, tempos e cues.
    </div>
  </section>

  <footer>Local e privado em <code>127.0.0.1:8260</code> · API: <code>/api/health</code> ·
  <code>/api/demo</code> · <code>POST /api/analisar</code> · <code>/api/ensaios?estreia=</code> ·
  <code>POST /api/ficha</code></footer>
</div>

<script>
const $ = (id) => document.getElementById(id);
const CORES = ["#a4133c", "#274156", "#2e5e4e", "#6b3a6e", "#96522b", "#3a6ea5"];
let analiseAtual = null;
function esc(s) { return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;"); }
async function postJson(rota, corpo) {
  const r = await fetch(rota, { method: "POST", headers: {"content-type":"application/json"}, body: JSON.stringify(corpo) });
  const dados = await r.json();
  if (!r.ok) throw new Error(dados.erro || ("HTTP " + r.status));
  return dados;
}
function corDo(nome) {
  const nomes = analiseAtual ? analiseAtual.personagens.map(p => p.nome) : [];
  return CORES[Math.max(0, nomes.indexOf(nome)) % CORES.length];
}
function mostrarCena(indice) {
  if (!analiseAtual) return;
  const item = analiseAtual.presenca[indice];
  const partes = item.rotulo.split(" — ");
  $("rotulo-cena").textContent = partes[0];
  $("titulo-cena").textContent = partes[1] || "";
  const cues = analiseAtual.cues.filter(c =>
    ("Ato " + c.ato + " · Cena " + c.cena) === partes[0]);
  $("cue-atual").textContent = cues.length
    ? cues.map(c => c.id + " — " + c.descricao).join(" · ") : "sem cue nesta cena";
  $("atores").innerHTML = item.personagens.map(nome =>
    '<div class="ator"><div class="cabeca"></div><div class="corpo" style="background:' +
    corDo(nome) + '"></div><div class="nome">' + esc(nome) + "</div></div>").join("");
  document.querySelectorAll(".cena-btn").forEach((b, i) =>
    b.classList.toggle("ativa", i === indice));
}
function montarBotoes() {
  $("botoes-cena").innerHTML = analiseAtual.presenca.map((item, i) =>
    '<button class="cena-btn" data-cena="' + i + '">' + esc(item.rotulo.split(" — ")[0]) + "</button>").join("");
  document.querySelectorAll(".cena-btn").forEach(b =>
    b.addEventListener("click", () => mostrarCena(Number(b.dataset.cena))));
}
async function analisar() {
  analiseAtual = await postJson("/api/analisar", { texto: $("texto").value });
  montarBotoes();
  mostrarCena(0);
  return analiseAtual;
}
$("btn-analisar").addEventListener("click", async () => {
  try {
    const a = await analisar();
    let html = "<p><strong>" + esc(a.titulo) + "</strong> · " + a.total_cenas + " cenas · " +
      a.total_falas + " falas · " + a.total_palavras + " palavras · duração estimada " +
      a.minutos_estimados + " min</p>";
    html += "<table><tr><th>Personagem</th><th>Falas</th><th>Palavras</th><th>Cenas</th><th>Entradas/saídas</th></tr>";
    a.personagens.forEach(p => {
      html += "<tr><td>" + esc(p.nome) + "</td><td>" + p.falas + "</td><td>" + p.palavras +
        "</td><td>" + p.cenas.length + "</td><td>" +
        p.eventos.map(e => (e.tipo === "entra" ? "entra" : "sai") + " na cena " + (e.cena + 1)).join("; ") +
        "</td></tr>";
    });
    html += "</table><p>Cues: " + a.cues.map(c => "<strong>" + c.id + "</strong> " + esc(c.descricao)).join(" · ") + "</p>";
    $("saida").innerHTML = html;
  } catch (e) { $("saida").innerHTML = '<p class="erro">' + esc(e.message) + "</p>"; }
});
$("btn-ensaios").addEventListener("click", async () => {
  const r = await fetch("/api/ensaios?estreia=" + encodeURIComponent($("estreia").value));
  const d = await r.json();
  $("saida").innerHTML = r.ok
    ? "<table><tr><th>Data</th><th>Dia</th><th>Sessão</th><th>Foco</th></tr>" +
      d.sessoes.map(s => "<tr><td>" + s.data + "</td><td>" + esc(s.dia_semana) + "</td><td>" +
        esc(s.tipo) + "</td><td>" + esc(s.foco) + "</td></tr>").join("") + "</table>"
    : '<p class="erro">' + esc(d.erro || "erro") + "</p>";
});
$("btn-ficha").addEventListener("click", async () => {
  try {
    const f = await postJson("/api/ficha", { texto: $("texto").value, estreia: $("estreia").value });
    $("saida").innerHTML = "<pre>" + esc(f.texto) + "</pre>";
  } catch (e) { $("saida").innerHTML = '<p class="erro">' + esc(e.message) + "</p>"; }
});
$("btn-luz").addEventListener("click", () => {
  $("feixe-esq").classList.toggle("apagado");
  $("feixe-dir").classList.toggle("apagado");
});
analisar().catch(() => {});
</script>
</body>
</html>
""".replace("__TEXTO__", texto)
