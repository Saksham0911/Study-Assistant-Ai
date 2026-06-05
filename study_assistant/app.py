# app.py  ─  Study Assistant  ·  Maximum Interactivity Edition
# Supports: PDF · DOCX · PPTX · XLSX · CSV  |  Max 15 files per upload batch

import os, tempfile, time
import streamlit as st
import streamlit.components.v1 as components
from rag_engine import load_and_split, build_vectorstore, get_qa_chain, SUPPORTED_EXTS, LLM_MODEL
from storage import save_session, load_session, clear_session

# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Study Assistant · AI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

MAX_FILES = 15   # max files per upload batch

# ══════════════════════════════════════════════════════════════════════════════
# CSS
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=Fira+Code:wght@400;500&display=swap');

*, *::before, *::after { box-sizing: border-box; }
html, body, [class*="css"] { font-family: 'Outfit', sans-serif; }
#MainMenu, footer, header { visibility: hidden; }

:root {
  --bg:      #070910;
  --surf:    #0e1117;
  --surf2:   #141720;
  --border:  #1c2030;
  --accent:  #00d4ff;
  --accent2: #7c3aed;
  --success: #10b981;
  --warning: #f59e0b;
  --danger:  #ef4444;
  --text:    #e2e8f0;
  --muted:   #4a5568;
  --glow:    0 0 20px rgba(0,212,255,0.15);
}

.stApp { background: var(--bg); color: var(--text); }
[data-testid="stSidebar"] { background: var(--surf) !important; border-right: 1px solid var(--border); }
[data-testid="stSidebar"] * { color: #c8cad4 !important; }

::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 10px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }

/* HEADER */
.app-header { display:flex; align-items:center; gap:14px; padding:8px 0 20px;
  border-bottom:1px solid var(--border); margin-bottom:20px; animation:fadeDown .6s ease both; }
.header-icon { width:46px; height:46px; background:#111820;
  border-radius:12px; display:flex; align-items:center; justify-content:center;
  border:1px solid #1e2a3a; flex-shrink:0; }
.header-title { font-size:1.6rem; font-weight:800; color:#fff; letter-spacing:-.5px; line-height:1; }
.header-sub { font-size:.78rem; color:var(--muted); font-family:'Fira Code',monospace; margin-top:3px; }

/* STATS */
.stats-bar { display:flex; gap:12px; margin-bottom:20px; animation:fadeUp .5s ease .2s both; }
.stat-chip { flex:1; padding:10px 14px; background:var(--surf2); border:1px solid var(--border);
  border-radius:10px; text-align:center; transition:all .3s; }
.stat-chip:hover { border-color:var(--accent); box-shadow:var(--glow); transform:translateY(-2px); }
.stat-num { font-size:1.3rem; font-weight:700; color:var(--accent); line-height:1; }
.stat-lbl { font-size:.68rem; color:var(--muted); margin-top:3px; text-transform:uppercase; letter-spacing:.5px; }

/* EMPTY STATE */
.empty-state { display:flex; flex-direction:column; align-items:center; justify-content:center;
  min-height:60vh; text-align:center; animation:fadeUp .6s ease both; }
.empty-card {
  width:130px; height:130px; border-radius:28px;
  background:linear-gradient(145deg,#141d2e,#0e1520);
  border:1px solid #1e2a40;
  box-shadow:0 20px 60px rgba(0,0,0,.5),0 0 0 1px rgba(255,255,255,.04);
  display:flex; align-items:center; justify-content:center;
  font-size:3.8rem; margin-bottom:28px;
  animation:float 4s ease-in-out infinite;
}
.empty-title {
  font-size:1.75rem; font-weight:800; margin-bottom:14px; line-height:1.2;
  background:linear-gradient(90deg,#00d4ff 0%,#a855f7 50%,#f472b6 100%);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text;
}
.empty-sub { font-size:.92rem; color:#8896a8; line-height:1.8; max-width:400px; }
.format-pills { display:flex; gap:10px; margin-top:24px; flex-wrap:wrap; justify-content:center; }
.fmt-pill {
  display:inline-flex; align-items:center; gap:7px; padding:8px 16px; border-radius:999px;
  background:#111620; border:1px solid #1e2a3a; font-size:.82rem; font-weight:600;
  color:#c8d4e0; transition:all .25s;
}
.fmt-pill:hover { border-color:var(--accent); box-shadow:var(--glow); transform:translateY(-2px); }
.fmt-dot { width:12px; height:12px; border-radius:3px; flex-shrink:0; }
.fmt-dot.pdf  { background:#ef4444; }
.fmt-dot.docx { background:#3b82f6; }
.fmt-dot.pptx { background:#f97316; }
.fmt-dot.xlsx { background:#22c55e; }
.fmt-dot.csv  { background:#94a3b8; }
.arrow-hint { margin-top:22px; font-size:.82rem; color:var(--accent);
  font-family:'Fira Code',monospace; animation:blink 1.5s ease-in-out infinite; }

/* CHAT */
.chat-outer { display:flex; margin:12px 0; animation:bubbleIn .35s cubic-bezier(.34,1.56,.64,1) both; }
.chat-outer.user { justify-content:flex-end; }
.chat-outer.bot  { justify-content:flex-start; }
.avatar { width:34px; height:34px; border-radius:10px; flex-shrink:0;
  display:flex; align-items:center; justify-content:center; font-size:1rem; margin-top:2px; }
.avatar.user { background:linear-gradient(135deg,#2563eb,#1d4ed8); margin-left:10px; order:2; }
.avatar.bot  { background:linear-gradient(135deg,var(--accent),var(--accent2)); margin-right:10px; }
.bubble { max-width:68%; padding:13px 17px; border-radius:16px; font-size:.93rem;
  line-height:1.65; position:relative; word-break:break-word; }
.bubble.user { background:linear-gradient(135deg,#1d4ed8,#2563eb); color:#fff;
  border-bottom-right-radius:4px; box-shadow:0 4px 20px rgba(37,99,235,.25); }
.bubble.bot  { background:var(--surf2); color:var(--text); border:1px solid var(--border);
  border-bottom-left-radius:4px; box-shadow:0 4px 16px rgba(0,0,0,.3); }
.bubble.bot:hover { border-color:rgba(0,212,255,.25); box-shadow:var(--glow); transition:all .25s; }
.copy-btn { position:absolute; top:8px; right:8px; background:rgba(255,255,255,.05);
  border:1px solid var(--border); color:var(--muted); border-radius:6px; padding:3px 8px;
  font-size:.7rem; cursor:pointer; opacity:0; transition:all .2s; font-family:'Fira Code',monospace; }
.bubble.bot:hover .copy-btn { opacity:1; }
.copy-btn:hover { background:var(--accent); color:#000; border-color:var(--accent); }

/* TYPING */
.typing-indicator { display:flex; align-items:center; gap:10px; padding:13px 17px;
  background:var(--surf2); border:1px solid var(--border);
  border-radius:16px; border-bottom-left-radius:4px; animation:bubbleIn .3s ease both; }
.typing-text { font-size:.82rem; color:var(--muted); font-family:'Fira Code',monospace; }
.typing-dots { display:flex; gap:4px; }
.typing-dots span { width:6px; height:6px; background:var(--accent);
  border-radius:50%; animation:typingDot 1.4s ease-in-out infinite; }
.typing-dots span:nth-child(2) { animation-delay:.2s; }
.typing-dots span:nth-child(3) { animation-delay:.4s; }

/* SOURCE CARDS */
.source-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:10px; margin-top:10px; }
.source-card { background:var(--surf); border:1px solid var(--border);
  border-left:3px solid var(--accent); border-radius:10px; padding:12px 14px; transition:all .25s; }
.source-card:hover { border-color:var(--accent); box-shadow:var(--glow); transform:translateY(-2px); }
.src-header { display:flex; align-items:center; gap:8px; margin-bottom:8px; }
.src-badge { background:rgba(0,212,255,.1); color:var(--accent); border:1px solid rgba(0,212,255,.2);
  border-radius:6px; font-size:.7rem; font-weight:600; padding:2px 8px;
  font-family:'Fira Code',monospace; flex-shrink:0; }
.src-file  { font-size:.78rem; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.src-chunk { font-size:.8rem; color:#6b7280; line-height:1.5; }

/* FILE TYPE BADGE */
.ftype-badge { display:inline-block; padding:2px 7px; border-radius:5px;
  font-size:.65rem; font-weight:700; font-family:'Fira Code',monospace; margin-right:4px; }
.ftype-pdf  { background:rgba(239,68,68,.12);  color:#f87171; border:1px solid rgba(239,68,68,.25); }
.ftype-docx { background:rgba(59,130,246,.12); color:#60a5fa; border:1px solid rgba(59,130,246,.25); }
.ftype-pptx { background:rgba(245,158,11,.12); color:#fbbf24; border:1px solid rgba(245,158,11,.25); }
.ftype-xlsx { background:rgba(16,185,129,.12); color:#34d399; border:1px solid rgba(16,185,129,.25); }
.ftype-csv  { background:rgba(124,58,237,.12); color:#a78bfa; border:1px solid rgba(124,58,237,.25); }
.ftype-jpg  { background:rgba(236,72,153,.12); color:#f472b6; border:1px solid rgba(236,72,153,.25); }
.ftype-jpeg { background:rgba(236,72,153,.12); color:#f472b6; border:1px solid rgba(236,72,153,.25); }
.ftype-png  { background:rgba(236,72,153,.12); color:#f472b6; border:1px solid rgba(236,72,153,.25); }
.ftype-webp { background:rgba(236,72,153,.12); color:#f472b6; border:1px solid rgba(236,72,153,.25); }
.ftype-gif  { background:rgba(236,72,153,.12); color:#f472b6; border:1px solid rgba(236,72,153,.25); }

/* PROGRESS STEPS */
.progress-steps { display:flex; flex-direction:column; gap:8px; }
.step { display:flex; align-items:center; gap:12px; padding:10px 14px;
  background:var(--surf2); border:1px solid var(--border); border-radius:10px; transition:all .3s; }
.step.active { border-color:var(--accent); box-shadow:var(--glow); }
.step.done   { border-color:rgba(16,185,129,.4); }
.step-icon { width:28px; height:28px; border-radius:50%; display:flex; align-items:center;
  justify-content:center; font-size:.85rem; flex-shrink:0; }
.step.active .step-icon { background:rgba(0,212,255,.15); animation:spinSlow 1.2s linear infinite; }
.step.done   .step-icon { background:rgba(16,185,129,.15); }
.step.wait   .step-icon { background:rgba(255,255,255,.03); }
.step-label { font-size:.85rem; font-weight:500; flex:1; }
.step.active .step-label { color:var(--accent); }
.step.done   .step-label { color:var(--success); }
.step.wait   .step-label { color:var(--muted); }
.step-sub { font-size:.74rem; color:var(--muted); font-family:'Fira Code',monospace; }

/* EMBED PROGRESS */
.embed-progress-wrap { background:var(--surf2); border:1px solid var(--border);
  border-radius:10px; padding:12px 16px; margin-top:8px; }
.embed-progress-label { display:flex; justify-content:space-between; font-size:.78rem;
  color:var(--muted); margin-bottom:8px; font-family:'Fira Code',monospace; }
.embed-progress-track { background:var(--border); border-radius:999px; height:6px; overflow:hidden; }
.embed-progress-fill { height:100%; border-radius:999px;
  background:linear-gradient(90deg,var(--accent),var(--accent2));
  transition:width .4s ease; box-shadow:0 0 8px rgba(0,212,255,.4); }

/* TOPIC INPUT */
.topic-section { padding:14px 4px 10px; margin-bottom:4px; }
.topic-label { font-size:.72rem; text-transform:uppercase; letter-spacing:1px;
  color:var(--muted); font-family:'Fira Code',monospace; margin-bottom:8px; }
.topic-set-badge {
  display:flex; align-items:center; gap:8px;
  padding:10px 14px; background:rgba(0,212,255,.06);
  border:1px solid rgba(0,212,255,.2); border-radius:10px; margin-bottom:4px;
}
.topic-set-name { font-size:.9rem; font-weight:600; color:var(--accent); flex:1;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.topic-set-icon { font-size:1rem; flex-shrink:0; }
.topic-gate {
  display:flex; flex-direction:column; align-items:center; justify-content:center;
  min-height:58vh; text-align:center; animation:fadeUp .5s ease both;
  padding:20px;
}
.topic-gate-icon { font-size:3rem; margin-bottom:16px;
  animation:float 3s ease-in-out infinite; }
.topic-gate-title { font-size:1.5rem; font-weight:800; margin-bottom:10px;
  background:linear-gradient(90deg,#00d4ff,#a855f7,#f472b6);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text; }
.topic-gate-sub { font-size:.9rem; color:#8896a8; line-height:1.7; max-width:380px; margin-bottom:24px; }
.topic-gate-arrow { font-size:.82rem; color:var(--accent);
  font-family:'Fira Code',monospace; animation:blink 1.5s ease-in-out infinite; }

/* RECENT CHATS PANEL */
.recents-header { display:flex; align-items:center; justify-content:space-between;
  margin-bottom:8px; }
.recents-title { font-size:.72rem; text-transform:uppercase; letter-spacing:1px;
  color:var(--muted); font-family:'Fira Code',monospace; }
.conv-item {
  display:flex; align-items:center; justify-content:space-between;
  padding:9px 12px; border-radius:8px; margin-bottom:4px;
  background:transparent; border:1px solid transparent;
  cursor:pointer; transition:all .2s; gap:8px;
}
.conv-item:hover { background:var(--surf2); border-color:var(--border); }
.conv-item.active { background:rgba(0,212,255,.06); border-color:rgba(0,212,255,.2); }
.conv-name { font-size:.82rem; color:#c8d4e0; white-space:nowrap;
  overflow:hidden; text-overflow:ellipsis; flex:1; line-height:1.4; }
.conv-item.active .conv-name { color:var(--accent); }
.conv-delete { font-size:.75rem; color:var(--muted); background:none; border:none;
  cursor:pointer; padding:2px 5px; border-radius:4px; opacity:0; transition:all .2s;
  flex-shrink:0; }
.conv-item:hover .conv-delete { opacity:1; }
.conv-delete:hover { color:#f87171; background:rgba(239,68,68,.1); }
.conv-empty { font-size:.8rem; color:var(--muted); text-align:center;
  padding:16px 8px; font-style:italic; }

/* MODE TOGGLE */
.mode-toggle-wrap { background:var(--surf2); border:1px solid var(--border);
  border-radius:12px; padding:12px 14px; margin-bottom:12px; }
.mode-toggle-title { font-size:.72rem; text-transform:uppercase; letter-spacing:1px;
  color:var(--muted); margin-bottom:10px; font-family:'Fira Code',monospace; }
.mode-cards { display:flex; gap:8px; }
.mode-card { flex:1; padding:10px 8px; border-radius:10px; border:1.5px solid var(--border);
  background:var(--surf); cursor:pointer; text-align:center; transition:all .25s; }
.mode-card.active-notes { border-color:#3b82f6; background:rgba(59,130,246,.08); }
.mode-card.active-solve { border-color:#a855f7; background:rgba(168,85,247,.08); }
.mode-card-icon { font-size:1.2rem; margin-bottom:4px; }
.mode-card-label { font-size:.75rem; font-weight:600; color:var(--text); }
.mode-card-sub   { font-size:.65rem; color:var(--muted); margin-top:2px; line-height:1.3; }
.limit-warning { background:rgba(239,68,68,.08); border:1px solid rgba(239,68,68,.3);
  border-radius:10px; padding:12px 16px; margin-bottom:8px; }
.limit-warning-title { font-size:.88rem; font-weight:700; color:#f87171; margin-bottom:4px; }
.limit-warning-sub { font-size:.8rem; color:#9ca3af; line-height:1.5; }

/* SIDEBAR WIDGETS */
.sidebar-label { font-size:.72rem; text-transform:uppercase; letter-spacing:1px;
  color:var(--muted); margin-bottom:8px; font-family:'Fira Code',monospace; }
.file-pill { display:flex; align-items:center; gap:8px; padding:8px 12px;
  background:var(--surf2); border:1px solid var(--border); border-radius:8px;
  margin-bottom:6px; transition:all .2s; }
.file-pill:hover { border-color:var(--accent); }
.file-dot  { width:7px; height:7px; border-radius:50%; background:var(--success); flex-shrink:0; }
.file-name { font-size:.8rem; color:var(--text); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; flex:1; }
.status-badge { display:inline-flex; align-items:center; gap:6px;
  padding:6px 14px; border-radius:999px; font-size:.78rem; font-weight:600; }
.status-badge.ready   { background:rgba(16,185,129,.1); color:var(--success); border:1px solid rgba(16,185,129,.3); }
.status-badge.waiting { background:rgba(245,158,11,.1);  color:var(--warning); border:1px solid rgba(245,158,11,.3); }
.status-dot { width:7px; height:7px; border-radius:50%; background:currentColor; }
.status-badge.ready .status-dot { animation:pulseDot 2s ease-in-out infinite; }

/* STREAMLIT OVERRIDES */
.stButton > button {
  background: linear-gradient(135deg,#0d9488,#0f766e) !important;
  color: #fff !important; border: none !important;
  border-radius: 10px !important; font-family: 'Outfit',sans-serif !important;
  font-weight: 600 !important; font-size: .9rem !important;
  transition: all .2s !important;
  box-shadow: 0 4px 15px rgba(13,148,136,.35) !important;
}
.stButton > button:hover { transform:translateY(-2px) !important; box-shadow:0 6px 20px rgba(13,148,136,.5) !important; }
.stButton > button:active { transform:translateY(0) !important; }
.stButton > button:disabled { background:var(--surf2) !important; color:var(--muted) !important; box-shadow:none !important; transform:none !important; }
[data-testid="stFileUploadDropzone"] { background:var(--surf2) !important;
  border:2px dashed var(--border) !important; border-radius:12px !important; transition:all .2s !important; }
[data-testid="stFileUploadDropzone"]:hover { border-color:var(--accent) !important; box-shadow:var(--glow) !important; }
[data-testid="stChatInputTextArea"] { background:var(--surf2) !important; color:var(--text) !important;
  border:1.5px solid var(--border) !important; border-radius:14px !important; font-family:'Outfit',sans-serif !important; }
[data-testid="stChatInputTextArea"]:focus { border-color:var(--accent) !important; box-shadow:var(--glow) !important; }
.stExpander { background:var(--surf2) !important; border:1px solid var(--border) !important; border-radius:10px !important; }

/* KEYFRAMES */
@keyframes fadeDown  { from{opacity:0;transform:translateY(-16px)}to{opacity:1;transform:none} }
@keyframes fadeUp    { from{opacity:0;transform:translateY(16px)} to{opacity:1;transform:none} }
@keyframes bubbleIn  { from{opacity:0;transform:scale(.92) translateY(10px)}to{opacity:1;transform:none} }
@keyframes pulse     { 0%,100%{box-shadow:0 0 0 0 rgba(0,212,255,.4)}50%{box-shadow:0 0 0 10px rgba(0,212,255,0)} }
@keyframes pulseDot  { 0%,100%{opacity:1}50%{opacity:.3} }
@keyframes float     { 0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)} }
@keyframes blink     { 0%,100%{opacity:1}50%{opacity:.3} }
@keyframes typingDot { 0%,60%,100%{transform:translateY(0);opacity:.4}30%{transform:translateY(-6px);opacity:1} }
@keyframes spinSlow  { from{transform:rotate(0deg)}to{transform:rotate(360deg)} }
</style>

<div id="toast-root" style="position:fixed;top:20px;right:20px;z-index:9999;display:flex;flex-direction:column;gap:8px;pointer-events:none;"></div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PARTICLES + TOAST + COPY JS
# ══════════════════════════════════════════════════════════════════════════════
components.html("""
<canvas id="pc" style="position:fixed;top:0;left:0;width:100%;height:100%;pointer-events:none;z-index:0;opacity:0.3;"></canvas>
<style>
  .toast{padding:11px 18px;border-radius:10px;font-size:.84rem;font-weight:500;min-width:200px;
    font-family:'Outfit',sans-serif;pointer-events:all;animation:tIn .3s ease both;box-shadow:0 8px 32px rgba(0,0,0,.5);}
  .toast.success{background:#052e16;color:#4ade80;border:1px solid #166534;}
  .toast.info{background:#0c1a2e;color:#00d4ff;border:1px solid rgba(0,212,255,.3);}
  .toast.error{background:#2d0f0f;color:#f87171;border:1px solid #7f1d1d;}
  @keyframes tIn  {from{opacity:0;transform:translateX(80px)}to{opacity:1;transform:none}}
  @keyframes tOut {from{opacity:1}to{opacity:0;transform:translateX(80px)}}
</style>
<script>
const canvas=document.getElementById('pc'),ctx=canvas.getContext('2d');
let pts=[],W,H;
function resize(){W=canvas.width=window.innerWidth;H=canvas.height=window.innerHeight;}
resize(); window.addEventListener('resize',resize);
for(let i=0;i<75;i++) pts.push({x:Math.random()*1920,y:Math.random()*1080,vx:(Math.random()-.5)*.35,vy:(Math.random()-.5)*.35});
function draw(){
  ctx.clearRect(0,0,W,H);
  pts.forEach(p=>{
    p.x+=p.vx;p.y+=p.vy;
    if(p.x<0)p.x=W;if(p.x>W)p.x=0;if(p.y<0)p.y=H;if(p.y>H)p.y=0;
    ctx.beginPath();ctx.arc(p.x,p.y,1.2,0,Math.PI*2);
    ctx.fillStyle='rgba(0,212,255,0.5)';ctx.fill();
  });
  for(let i=0;i<pts.length;i++) for(let j=i+1;j<pts.length;j++){
    const dx=pts[i].x-pts[j].x,dy=pts[i].y-pts[j].y,d=Math.hypot(dx,dy);
    if(d<130){ctx.beginPath();ctx.moveTo(pts[i].x,pts[i].y);ctx.lineTo(pts[j].x,pts[j].y);
      ctx.strokeStyle=`rgba(0,212,255,${.07*(1-d/130)})`;ctx.lineWidth=.7;ctx.stroke();}
  }
  requestAnimationFrame(draw);
}
draw();
window.showToast=function(msg,type='info',dur=2800){
  const root=window.parent.document.getElementById('toast-root');if(!root)return;
  const el=window.parent.document.createElement('div');
  el.className='toast '+type;el.textContent=msg;root.appendChild(el);
  setTimeout(()=>{el.style.animation='tOut .3s ease both';setTimeout(()=>el.remove(),300);},dur);
};
// Answer store — keyed by index, populated by Python via registerAnswer()
window._answers = {};
window.registerAnswer = function(idx, text){
  window._answers[idx] = text;
};
// Copy by index — no answer text ever lives in an HTML attribute
window.copyAnswer = function(idx){
  const text = window._answers[idx];
  if(!text){ window.showToast('Nothing to copy','error',1500); return; }
  navigator.clipboard.writeText(text)
    .then(()=>window.showToast('✓ Copied to clipboard','success',2000))
    .catch(()=>window.showToast('Could not copy','error',2000));
};
window.scrollToBottom=function(){
  const main=window.parent.document.querySelector('[data-testid="stAppViewContainer"]');
  if(main)main.scrollTo({top:main.scrollHeight,behavior:'smooth'});
};
</script>
""", height=0)


# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE  —  load from disk on first run, then keep in memory
# ══════════════════════════════════════════════════════════════════════════════
_saved = load_session()   # {} if no save file yet

for k, v in {
    "vectorstore":    None,
    "chain":          None,
    "chat_history":   [],
    "indexed_files":  [],
    "total_chunks":   0,
    "mode":           _saved.get("mode", "notes"),
    "conversations":  _saved.get("conversations", []),
    "active_conv_id": _saved.get("active_conv_id", None),
    "conv_counter":   _saved.get("conv_counter", 0),
    "conv_search":    "",
    "topic_name":     _saved.get("topic_name", ""),
    "topic_set":      _saved.get("topic_set", False),
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# On restart: if there's an active conversation, restore its chat history
# and make sure topic_set is True so the page renders correctly
if st.session_state.active_conv_id is not None and not st.session_state.chat_history:
    active = next(
        (c for c in st.session_state.conversations
         if c["id"] == st.session_state.active_conv_id), None
    )
    if active:
        st.session_state.chat_history = list(active["history"])
        st.session_state.topic_name   = active["name"]
        st.session_state.topic_set    = True



# ── Helper: file type → badge CSS class ───────────────────────────────────────
def ext_badge(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    return f'<span class="ftype-badge ftype-{ext}">{ext.upper()}</span>'


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div style="padding:0 4px 16px;animation:fadeDown .5s ease both;">
      <div style="font-size:1.1rem;font-weight:700;color:#fff;display:flex;align-items:center;gap:10px;">
        <div style="width:38px;height:38px;border-radius:10px;background:#111820;border:1px solid #1e2a3a;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
          <svg width="22" height="22" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect x="1" y="1" width="9" height="9" rx="2" fill="#ef4444"/>
            <rect x="12" y="1" width="9" height="9" rx="2" fill="#3b82f6"/>
            <rect x="1" y="12" width="9" height="9" rx="2" fill="#22c55e"/>
            <rect x="12" y="12" width="9" height="9" rx="2" fill="#f59e0b"/>
          </svg>
        </div>
        Study Assistant
      </div>
      <div style="font-size:.73rem;color:#4a5568;font-family:'Fira Code',monospace;margin-top:4px;padding-left:48px;">
        local · offline · gemma3:4b
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="sidebar-label">🏷️ Topic Name</div>', unsafe_allow_html=True)

    # ── If topic already set — show badge + change option ────────────────────
    if st.session_state.topic_set:
        st.markdown(f"""
        <div class="topic-set-badge">
          <div class="topic-set-icon">📌</div>
          <div class="topic-set-name">{st.session_state.topic_name}</div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("✏️  Change Topic", use_container_width=True, key="change_topic_btn"):
            st.session_state.topic_set  = False
            st.session_state.topic_name = ""
            st.rerun()
    else:
        # ── Topic input form ─────────────────────────────────────────────────
        topic_input = st.text_input(
            "Topic",
            value=st.session_state.topic_name,
            placeholder="e.g. Analog Electronics, VLSI...",
            label_visibility="collapsed",
            key="topic_input_field"
        )
        if st.button("✅  Set Topic", use_container_width=True, key="set_topic_btn",
                     disabled=not topic_input.strip()):
            name = topic_input.strip()
            st.session_state.topic_name = name
            st.session_state.topic_set  = True
            # ── Immediately add to recents as a new empty conversation ───────
            # Only add if this topic name isn't already in recents
            already_exists = any(c["name"] == name for c in st.session_state.conversations)
            if not already_exists:
                cid = st.session_state.conv_counter
                st.session_state.conversations.insert(0, {
                    "id":      cid,
                    "name":    name,
                    "history": [],
                    "mode":    st.session_state.mode
                })
                st.session_state.active_conv_id = cid
                st.session_state.conv_counter  += 1
                save_session(st.session_state)
            else:
                # Topic exists — load that conversation
                existing = next(c for c in st.session_state.conversations if c["name"] == name)
                st.session_state.active_conv_id = existing["id"]
                st.session_state.chat_history   = list(existing["history"])
            st.rerun()
        st.caption("⚠️ Set a topic name first to unlock upload & chat.")

    st.divider()

    # ══════════════════════════════════════════════════════════════════════════
    # RECENT CHATS — right below topic name
    # ══════════════════════════════════════════════════════════════════════════
    rc1, rc2 = st.columns([2, 1])
    with rc1:
        st.markdown('<div class="recents-title">🕘 Recents</div>', unsafe_allow_html=True)
    with rc2:
        if st.button("＋ New", key="new_chat_btn", use_container_width=True):
            # Auto-update current active conversation before resetting
            if st.session_state.chat_history and st.session_state.active_conv_id is not None:
                for c in st.session_state.conversations:
                    if c["id"] == st.session_state.active_conv_id:
                        c["history"] = list(st.session_state.chat_history)
                        break
            st.session_state.chat_history   = []
            st.session_state.active_conv_id = None
            st.session_state.topic_name     = ""
            st.session_state.topic_set      = False
            save_session(st.session_state)
            st.rerun()

    # Search box
    search_val = st.text_input(
        "Search chats", value=st.session_state.conv_search,
        placeholder="🔍  Search by topic name…",
        label_visibility="collapsed", key="conv_search_input"
    )
    if search_val != st.session_state.conv_search:
        st.session_state.conv_search = search_val
        st.rerun()

    # Filter conversations
    q = st.session_state.conv_search.strip().lower()
    filtered = [c for c in st.session_state.conversations if q in c["name"].lower()] if q else st.session_state.conversations

    if not filtered:
        msg = "No chats match your search." if q else "No topics yet.<br>Enter a topic name above to begin."
        st.markdown(f'<div class="conv-empty">{msg}</div>', unsafe_allow_html=True)
    else:
        for conv in filtered:
            is_active = (st.session_state.active_conv_id == conv["id"])
            c1, c2 = st.columns([5, 1])
            with c1:
                label = f"{'▶  ' if is_active else ''}{conv['name']}"
                if st.button(label, key=f"load_{conv['id']}", use_container_width=True):
                    st.session_state.chat_history   = list(conv["history"])
                    st.session_state.active_conv_id = conv["id"]
                    st.session_state.mode           = conv["mode"]
                    st.session_state.topic_name     = conv["name"]
                    st.session_state.topic_set      = True
                    save_session(st.session_state)
                    st.rerun()
            with c2:
                if st.button("✕", key=f"del_{conv['id']}"):
                    st.session_state.conversations = [c for c in st.session_state.conversations if c["id"] != conv["id"]]
                    if st.session_state.active_conv_id == conv["id"]:
                        st.session_state.active_conv_id = None
                        st.session_state.chat_history   = []
                        st.session_state.topic_name     = ""
                        st.session_state.topic_set      = False
                    save_session(st.session_state)
                    st.rerun()

    # Rename input — shown when a conversation is active
    if st.session_state.active_conv_id is not None:
        active_conv = next((c for c in st.session_state.conversations if c["id"] == st.session_state.active_conv_id), None)
        if active_conv:
            new_name = st.text_input(
                "✏️ Rename", value=active_conv["name"],
                placeholder="Rename this topic…",
                label_visibility="visible",
                key=f"rename_{active_conv['id']}"
            )
            if new_name.strip() and new_name.strip() != active_conv["name"]:
                for c in st.session_state.conversations:
                    if c["id"] == active_conv["id"]:
                        c["name"] = new_name.strip()
                st.session_state.topic_name = new_name.strip()
                save_session(st.session_state)
                st.rerun()

    st.divider()

    # ── Everything below is gated behind topic being set ─────────────────────
    if not st.session_state.topic_set:
        st.stop()

    st.markdown('<div class="sidebar-label">📂 Upload Notes</div>', unsafe_allow_html=True)
    st.caption("PDF · DOCX · PPTX · XLSX · CSV · PNG · JPG — up to 15 files at once")

    # ── Uploader ─────────────────────────────────────────────────────────────
    uploaded_files = st.file_uploader(
        "Files",
        type=["pdf", "docx", "pptx", "xlsx", "csv", "jpg", "jpeg", "png", "webp", "gif"],
        accept_multiple_files=True,
        label_visibility="collapsed"
    )

    # ── Validate file count ───────────────────────────────────────────────────
    over_limit = uploaded_files and len(uploaded_files) > MAX_FILES
    valid_files = uploaded_files[:MAX_FILES] if over_limit else uploaded_files

    if over_limit:
        st.markdown(f"""
        <div class="limit-warning">
          <div class="limit-warning-title">⚠️ Too many files selected ({len(uploaded_files)})</div>
          <div class="limit-warning-sub">
            Only <strong>{MAX_FILES} files</strong> can be uploaded at once.<br>
            The first {MAX_FILES} files will be processed.<br>
            You can upload another batch after indexing.
          </div>
        </div>
        """, unsafe_allow_html=True)

    # Show selected file summary
    if valid_files:
        total_mb = sum(f.size for f in valid_files) / (1024 * 1024)
        color    = "#f87171" if over_limit else "#00d4ff"
        label    = f"{len(valid_files)}/{MAX_FILES}" if over_limit else str(len(valid_files))
        st.markdown(
            f'<div style="font-size:.78rem;color:{color};font-family:Fira Code,monospace;margin-bottom:8px;">'
            f'📎 {label} file(s) selected · {total_mb:.1f} MB</div>',
            unsafe_allow_html=True
        )

    process_btn = st.button(
        "⚙️  Index Files" if not st.session_state.indexed_files else "🔄  Re-index Files",
        disabled=not valid_files,
        use_container_width=True
    )

    # Warn user if images are selected — they take longer to process
    if valid_files:
        img_exts = {".jpg",".jpeg",".png",".webp",".gif"}
        img_count = sum(1 for f in valid_files if os.path.splitext(f.name)[1].lower() in img_exts)
        if img_count > 0:
            st.markdown(f"""
            <div style="background:rgba(236,72,153,.08);border:1px solid rgba(236,72,153,.25);
              border-radius:8px;padding:9px 12px;font-size:.78rem;color:#f9a8d4;margin-top:6px;">
              🖼️ <strong>{img_count} image(s)</strong> selected — Gemma will read and
              transcribe each one using vision AI. This takes <strong>1–3 min per image</strong>.
            </div>
            """, unsafe_allow_html=True)

    # ── Indexing with step progress ───────────────────────────────────────────
    if process_btn and valid_files:
        steps_ph    = st.empty()
        progress_ph = st.empty()

        STEPS = [
            ("📄", "Reading files"),
            ("✂️",  "Splitting into chunks"),
            ("🧬", "Embedding chunks"),
            ("🗂️", "Building FAISS index"),
            ("✅", "Ready!"),
        ]

        def show_steps(active_idx, sub_text=""):
            html = '<div class="progress-steps">'
            for i, (icon, label) in enumerate(STEPS):
                cls = "done" if i < active_idx else ("active" if i == active_idx else "wait")
                sub = f'<div class="step-sub">{sub_text}</div>' if (i == active_idx and sub_text) else ""
                html += (f'<div class="step {cls}"><div class="step-icon">{icon}</div>'
                         f'<div class="step-label">{label}{sub}</div></div>')
            steps_ph.markdown(html + '</div>', unsafe_allow_html=True)

        def show_embed_progress(done, total):
            pct = int(done / total * 100)
            progress_ph.markdown(f"""
            <div class="embed-progress-wrap">
              <div class="embed-progress-label">
                <span>Embedding chunks…</span>
                <span>{done} / {total} ({pct}%)</span>
              </div>
              <div class="embed-progress-track">
                <div class="embed-progress-fill" style="width:{pct}%;"></div>
              </div>
            </div>
            """, unsafe_allow_html=True)
            show_steps(2, f"{done}/{total} chunks embedded")

        tmp_paths = []
        try:
            show_steps(0); time.sleep(0.2)
            for f in valid_files:
                ext = os.path.splitext(f.name)[1].lower()
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                tmp.write(f.read()); tmp.close()
                tmp_paths.append((tmp.name, f.name))

            show_steps(1); time.sleep(0.2)
            chunks = load_and_split(tmp_paths)   # pass (temp_path, original_name) tuples

            show_steps(2, "starting…")
            vs = build_vectorstore(chunks, progress_callback=show_embed_progress)
            progress_ph.empty()

            show_steps(3); time.sleep(0.3)
            st.session_state.vectorstore   = vs
            st.session_state.chain         = get_qa_chain(vs)
            st.session_state.indexed_files = [n for _, n in tmp_paths]
            st.session_state.total_chunks  = len(chunks)
            st.session_state.chat_history  = []
            st.session_state.active_conv_id = None   # new index = new session

            show_steps(4); time.sleep(0.7)
            steps_ph.empty()

        except Exception as e:
            steps_ph.empty(); progress_ph.empty()
            st.error(f"❌ {e}")
        finally:
            for path, _ in tmp_paths:
                if os.path.exists(path): os.unlink(path)

    # ── Status & file list ────────────────────────────────────────────────────
    if st.session_state.indexed_files:
        st.markdown('<div class="status-badge ready"><div class="status-dot"></div>Ready to answer</div>', unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="sidebar-label">Indexed Files</div>', unsafe_allow_html=True)
        for name in st.session_state.indexed_files:
            st.markdown(
                f'<div class="file-pill">'
                f'<div class="file-dot"></div>'
                f'{ext_badge(name)}'
                f'<div class="file-name" title="{name}">{name}</div>'
                f'</div>',
                unsafe_allow_html=True
            )
        if st.button("🗑️  Clear All", use_container_width=True):
            for k in ["vectorstore","chain","chat_history","indexed_files"]:
                st.session_state[k] = None if k in ["vectorstore","chain"] else []
            st.session_state.total_chunks   = 0
            st.session_state.active_conv_id = None
            save_session(st.session_state)
            st.rerun()
    else:
        st.markdown('<div class="status-badge waiting"><div class="status-dot"></div>No files loaded</div>', unsafe_allow_html=True)

    st.divider()

    # ── Mode toggle ───────────────────────────────────────────────────────────
    st.markdown('<div class="sidebar-label">🧠 Answer Mode</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        notes_cls = "mode-card active-notes" if st.session_state.mode == "notes" else "mode-card"
        if st.button("📄\nNotes Only", use_container_width=True, key="btn_notes"):
            st.session_state.mode = "notes"
            st.rerun()
    with col2:
        solve_cls = "mode-card active-solve" if st.session_state.mode == "solve" else "mode-card"
        if st.button("🧮\nSolve Mode", use_container_width=True, key="btn_solve"):
            st.session_state.mode = "solve"
            st.rerun()

    # Show current mode indicator
    if st.session_state.mode == "notes":
        st.markdown("""
        <div style="background:rgba(59,130,246,.08);border:1px solid rgba(59,130,246,.25);
          border-radius:8px;padding:8px 12px;font-size:.78rem;color:#93c5fd;margin-top:4px;">
          📄 <strong>Notes Only</strong> — answers strictly from your uploaded files
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background:rgba(168,85,247,.08);border:1px solid rgba(168,85,247,.25);
          border-radius:8px;padding:8px 12px;font-size:.78rem;color:#c4b5fd;margin-top:4px;">
          🧮 <strong>Solve Mode</strong> — uses your notes + AI reasoning to solve new problems
        </div>""", unsafe_allow_html=True)

    st.divider()

    with st.expander("ℹ️  How it works"):
        st.markdown("""
**Supported formats**
📕 PDF · 📘 DOCX · 📙 PPTX · 📗 XLSX · 📄 CSV

**Upload rules**
- Max **15 files** per batch
- After indexing you can upload another batch at any time — it will replace the current index

**Pipeline**
① Files split into 600-token overlapping chunks
② Batched embedding via `nomic-embed-text`
③ FAISS vector index built from all chunks
④ Your question retrieves top-3 matching chunks
⑤ Gemma 3 4B writes a grounded answer

🔒 *100% local. Nothing leaves your machine.*
        """)

# ══════════════════════════════════════════════════════════════════════════════
# MAIN AREA
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="app-header">
  <div class="header-icon" style="background:#111820;border:1px solid #1e2a3a;display:flex;align-items:center;justify-content:center;">
    <svg width="26" height="26" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="1" y="1" width="9" height="9" rx="2" fill="#ef4444"/>
      <rect x="12" y="1" width="9" height="9" rx="2" fill="#3b82f6"/>
      <rect x="1" y="12" width="9" height="9" rx="2" fill="#22c55e"/>
      <rect x="12" y="12" width="9" height="9" rx="2" fill="#f59e0b"/>
    </svg>
  </div>
  <div>
    <div class="header-title">Study Assistant</div>
    <div class="header-sub">pdf · docx · pptx · xlsx · csv · gemma3:4b</div>
  </div>
</div>
""", unsafe_allow_html=True)

if st.session_state.indexed_files:
    st.markdown(f"""
    <div class="stats-bar">
      <div class="stat-chip"><div class="stat-num">{len(st.session_state.indexed_files)}</div><div class="stat-lbl">Files</div></div>
      <div class="stat-chip"><div class="stat-num">{st.session_state.total_chunks}</div><div class="stat-lbl">Chunks</div></div>
      <div class="stat-chip"><div class="stat-num">{len(st.session_state.chat_history)}</div><div class="stat-lbl">Asked</div></div>
    </div>
    """, unsafe_allow_html=True)

if st.session_state.chain is None:
    if not st.session_state.topic_set:
        # ── No topic set — show gate screen then stop ─────────────────────────
        st.markdown("""
        <div class="topic-gate">
          <div class="topic-gate-icon">🎯</div>
          <div class="topic-gate-title">Start a new topic and dive in!</div>
          <div class="topic-gate-sub">
            Enter a topic name in the sidebar to get started.<br>
            This helps organise your study sessions<br>
            and keeps your chats easy to find later.
          </div>
          <div class="topic-gate-arrow">← enter a topic name to begin</div>
        </div>
        """, unsafe_allow_html=True)
        st.stop()   # nothing else to show — no topic, no history

    elif st.session_state.chat_history:
        # ── Topic set, has history, no files this session ────────────────────
        st.markdown(f"""
        <div style="background:rgba(0,212,255,.06);border:1px solid rgba(0,212,255,.2);
          border-radius:12px;padding:14px 18px;margin-bottom:16px;font-size:.88rem;color:#8896a8;">
          📂 <strong style="color:#00d4ff">{st.session_state.topic_name}</strong>
          &nbsp;— re-upload your files to ask new questions.
          Previous conversation is shown below.
        </div>
        """, unsafe_allow_html=True)

    else:
        # ── Topic set, no history, no files — show compact welcome ───────────
        st.markdown(f"""
        <div style="text-align:center;padding:32px 20px 24px;animation:fadeUp .5s ease both;">
          <div style="font-size:2.8rem;margin-bottom:14px;animation:float 4s ease-in-out infinite;">💬</div>
          <div style="font-size:1.4rem;font-weight:800;margin-bottom:10px;
            background:linear-gradient(90deg,#00d4ff,#a855f7,#f472b6);
            -webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;">
            All set to study together!
          </div>
          <div style="font-size:.9rem;color:#8896a8;line-height:1.7;max-width:380px;margin:0 auto 20px;">
            Topic: <strong style="color:#00d4ff">{st.session_state.topic_name}</strong><br>
            Ask me anything — I'll answer from my own knowledge.<br>
            Or attach an image 🖼️ below. Upload notes from the sidebar for reference answers.
          </div>
        </div>
        """, unsafe_allow_html=True)

# ── Render chat history ───────────────────────────────────────────────────────
for idx, entry in enumerate(st.session_state.chat_history):
    st.markdown(f"""
    <div class="chat-outer user">
      <div class="bubble user">{entry["question"]}</div>
      <div class="avatar user">👤</div>
    </div>""", unsafe_allow_html=True)

    components.html(
        f"<script>window.parent.registerAnswer && window.parent.registerAnswer({idx}, {repr(entry['answer'])});</script>",
        height=0
    )
    st.markdown(f"""
    <div class="chat-outer bot">
      <div class="avatar bot">⚡</div>
      <div class="bubble bot">
        {entry["answer"]}
        <button class="copy-btn" onclick="window.parent.copyAnswer({idx})">copy</button>
      </div>
    </div>""", unsafe_allow_html=True)

    if entry["sources"]:
        with st.expander(f"📄 {len(entry['sources'])} source chunk(s) — click to inspect"):
            html = '<div class="source-grid">'
            for src in entry["sources"]:
                html += (f'<div class="source-card">'
                         f'<div class="src-header">'
                         f'<span class="src-badge">Pg {src["page"]}</span>'
                         f'<span class="src-file" title="{src["file"]}">{src["file"]}</span>'
                         f'</div><div class="src-chunk">{src["chunk"]}</div></div>')
            st.markdown(html + '</div>', unsafe_allow_html=True)

# ── Compact image attach + chat input row ────────────────────────────────────
st.markdown("""
<style>
/* Make the image upload column look like a small icon button */
div[data-testid="stFileUploadDropzone"] {
  background: var(--surf2) !important;
  border: 1.5px solid var(--border) !important;
  border-radius: 12px !important;
  padding: 0 !important;
  min-height: 52px !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  transition: all .2s !important;
  cursor: pointer !important;
}
div[data-testid="stFileUploadDropzone"]:hover {
  border-color: #f472b6 !important;
  box-shadow: 0 0 14px rgba(244,114,182,.2) !important;
}
/* Hide all the default text inside the dropzone */
div[data-testid="stFileUploadDropzone"] span,
div[data-testid="stFileUploadDropzone"] p,
div[data-testid="stFileUploadDropzone"] small,
div[data-testid="stFileUploaderDropzoneInstructions"] { display: none !important; }
/* Hide the cloud upload icon */
div[data-testid="stFileUploadDropzone"] svg { display: none !important; }
/* Make the whole dropzone look like a single icon */
div[data-testid="stFileUploadDropzone"]::before {
  content: "🖼️";
  font-size: 1.4rem;
  line-height: 1;
}
/* Uploaded file pill styling */
[data-testid="stFileUploaderFile"] {
  background: rgba(244,114,182,.08) !important;
  border: 1px solid rgba(244,114,182,.25) !important;
  border-radius: 8px !important;
  font-size: .75rem !important;
}
</style>
""", unsafe_allow_html=True)

img_col, chat_col = st.columns([1, 11])

with img_col:
    chat_image = st.file_uploader(
        "img",
        type=["jpg","jpeg","png","webp","gif"],
        key="chat_image_upload",
        label_visibility="collapsed"
    )

with chat_col:
    if chat_image:
        st.markdown(f"""
        <div style="font-size:.75rem;color:#f472b6;font-family:'Fira Code',monospace;
          margin-bottom:4px;">✅ {chat_image.name} attached — ask your question below</div>
        """, unsafe_allow_html=True)

# Chat input placeholder adapts to current state
if st.session_state.chain:
    chat_placeholder = "Ask anything from your notes…"
elif st.session_state.topic_set:
    chat_placeholder = f"Ask me anything about {st.session_state.topic_name}…"
else:
    chat_placeholder = "Set a topic to start chatting…"

question = st.chat_input(
    chat_placeholder,
    disabled=not st.session_state.topic_set
)

if question:
    # ── Handle image question ─────────────────────────────────────────────────
    if chat_image:
        import ollama as _ollama

        # Show user bubble with image preview + question
        st.markdown(f"""
        <div class="chat-outer user">
          <div class="bubble user">
            🖼️ <em style="font-size:.85rem;opacity:.8">{chat_image.name}</em><br>{question}
          </div>
          <div class="avatar user">👤</div>
        </div>""", unsafe_allow_html=True)

        thinking_ph = st.empty()
        thinking_ph.markdown("""
        <div class="chat-outer bot">
          <div class="avatar bot">⚡</div>
          <div class="typing-indicator">
            <span class="typing-text">Reading image</span>
            <div class="typing-dots"><span></span><span></span><span></span></div>
          </div>
        </div>""", unsafe_allow_html=True)

        try:
            img_bytes = chat_image.read()
            response  = _ollama.chat(
                model=LLM_MODEL,
                messages=[{
                    "role": "user",
                    "content": (
                        "You are a helpful study assistant. "
                        "The student has shared an image and asked a question about it.\n\n"
                        f"Question: {question}\n\n"
                        "Please analyse the image carefully and answer the question in detail. "
                        "If the image contains text, diagrams, formulas, or data — reference them specifically."
                    ),
                    "images": [img_bytes]
                }]
            )
            answer   = response["message"]["content"].strip()
            src_docs = []
        except Exception as e:
            answer   = f"❌ Could not analyse image: {e}"
            src_docs = []

        thinking_ph.empty()

    # ── Free chat — no files indexed, answer from AI's own knowledge ─────────
    elif st.session_state.chain is None:
        import ollama as _ollama

        st.markdown(f"""
        <div class="chat-outer user">
          <div class="bubble user">{question}</div>
          <div class="avatar user">👤</div>
        </div>""", unsafe_allow_html=True)

        thinking_ph = st.empty()
        thinking_ph.markdown("""
        <div class="chat-outer bot">
          <div class="avatar bot">⚡</div>
          <div class="typing-indicator">
            <span class="typing-text">Thinking</span>
            <div class="typing-dots"><span></span><span></span><span></span></div>
          </div>
        </div>""", unsafe_allow_html=True)

        # Build conversation history string for context
        hist_lines = []
        for h in st.session_state.chat_history[-3:]:
            hist_lines.append(f"Student: {h['question']}")
            hist_lines.append(f"Assistant: {h['answer']}\n")
        hist_str = "\n".join(hist_lines) if hist_lines else ""

        try:
            prompt = (
                f"You are an expert study assistant helping a student with the topic: "
                f"\"{st.session_state.topic_name}\".\n"
                f"Answer clearly, thoroughly, and accurately from your own knowledge.\n"
                f"Show step-by-step working for problems. Use bullet points for multi-part answers.\n"
            )
            if hist_str:
                prompt += f"\nConversation so far:\n{hist_str}\n"
            prompt += f"\nStudent's question: {question}\n\nAnswer:"

            response = _ollama.chat(
                model=LLM_MODEL,
                messages=[{"role": "user", "content": prompt}]
            )
            answer   = response["message"]["content"].strip()
            src_docs = []
        except Exception as e:
            answer   = f"❌ Error: {e}"
            src_docs = []

        thinking_ph.empty()

    # ── Handle normal text question ───────────────────────────────────────────
    else:
        st.markdown(f"""
        <div class="chat-outer user">
          <div class="bubble user">{question}</div>
          <div class="avatar user">👤</div>
        </div>""", unsafe_allow_html=True)

        thinking_ph = st.empty()
        thinking_label = "Searching notes" if st.session_state.mode == "notes" else "Thinking & solving"
        thinking_ph.markdown(f"""
        <div class="chat-outer bot">
          <div class="avatar bot">⚡</div>
          <div class="typing-indicator">
            <span class="typing-text">{thinking_label}</span>
            <div class="typing-dots"><span></span><span></span><span></span></div>
          </div>
        </div>""", unsafe_allow_html=True)

        try:
            result   = st.session_state.chain.invoke({
                "query":   question,
                "mode":    st.session_state.mode,
                "history": st.session_state.chat_history
            })
            answer   = result["result"].strip()
            src_docs = result.get("source_documents", [])
        except Exception as e:
            answer   = f"❌ Error: {e}"
            src_docs = []

        thinking_ph.empty()

    sources = [{
        "page":  int(d.metadata.get("page", 0)) + 1,
        "file":  d.metadata.get("source", "unknown"),
        "chunk": d.page_content[:350] + ("…" if len(d.page_content) > 350 else "")
    } for d in src_docs]

    new_idx = len(st.session_state.chat_history)
    components.html(
        f"<script>window.parent.registerAnswer && window.parent.registerAnswer({new_idx}, {repr(answer)});</script>",
        height=0
    )
    st.markdown(f"""
    <div class="chat-outer bot">
      <div class="avatar bot">⚡</div>
      <div class="bubble bot">
        {answer}
        <button class="copy-btn" onclick="window.parent.copyAnswer({new_idx})">copy</button>
      </div>
    </div>""", unsafe_allow_html=True)

    if sources:
        with st.expander(f"📄 {len(sources)} source chunk(s) — click to inspect"):
            html = '<div class="source-grid">'
            for src in sources:
                html += (f'<div class="source-card">'
                         f'<div class="src-header">'
                         f'<span class="src-badge">Pg {src["page"]}</span>'
                         f'<span class="src-file" title="{src["file"]}">{src["file"]}</span>'
                         f'</div><div class="src-chunk">{src["chunk"]}</div></div>')
            st.markdown(html + '</div>', unsafe_allow_html=True)

    st.session_state.chat_history.append({
        "question": f"[Image: {chat_image.name}] {question}" if chat_image else question,
        "answer":   answer,
        "sources":  sources,
        "mode":     st.session_state.mode
    })

    # ── Auto-save / update conversation in recents ────────────────────────────
    if st.session_state.active_conv_id is None:
        cid  = st.session_state.conv_counter
        # Use user-provided topic name — fall back to first question if somehow empty
        name = st.session_state.topic_name if st.session_state.topic_name else question[:45]
        st.session_state.conversations.insert(0, {
            "id":      cid,
            "name":    name,
            "history": list(st.session_state.chat_history),
            "mode":    st.session_state.mode
        })
        st.session_state.active_conv_id = cid
        st.session_state.conv_counter  += 1
    else:
        # Update existing conversation's history
        for c in st.session_state.conversations:
            if c["id"] == st.session_state.active_conv_id:
                c["history"] = list(st.session_state.chat_history)
                c["mode"]    = st.session_state.mode
                break

    # Persist to disk so app resumes from here on next launch
    save_session(st.session_state)

    components.html("<script>setTimeout(()=>window.parent.scrollToBottom&&window.parent.scrollToBottom(),200);</script>", height=0)
