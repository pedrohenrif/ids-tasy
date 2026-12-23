XPATH_ATENDIMENTO_CONSULTAS = (
    "/html/body/div[5]/div/div/div/div/div[2]/div/div/div[1]/div[2]/div/div/div"
    "/div[3]/div/div[2]/div[1]/div[2]/table[3]/tbody/tr/td/div"
)
XPATH_LINHAS_GRID = (
    "/html/body/div[5]/div/div/div/div/div[2]/div/div/div[3]/div/div/div/div"
    "/div[2]/div[2]/div/div/div/div/div/div/div/div/div/div/div/div/div/div"
    "/div[2]/div/div/div/div/div[2]/div[2]/div/div/div/div/div/div/div/div"
    "/div/div/div/div/div/div/div[2]/div[1]/div/div/div/div/div[3]/div/div"
    "/div/div/div[3]/div[2]/div[2]/div/div[2]/table"
)
XPATH_LINHAS_GRID_NOME = (
    "//div[contains(@class,'x-grid') and .//*[contains(normalize-space(.),'Nome do Usuário')]]"
    "//table[contains(@class,'x-grid-item')]"
)
XPATH_CELULA_NOME = ".//tbody/tr/td[7]/div"

JS_COLUNA_NOME = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
const cabecalhos = document.querySelectorAll('.x-column-header');
for (const cabecalho of cabecalhos) {
  if (limpar(cabecalho) === 'Nome do Usuário') return cabecalho.id || '';
}
return '';
"""

JS_CLICAR_PROGRAMA = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const nome = (arguments[0] || '').toLowerCase();
function clicar(doc) {
  if (!doc || !doc.body) return '';
  const walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    const texto = (node.nodeValue || '').replace(/\\u00a0/g, ' ').replace(/\\s+/g, ' ').trim();
    if (texto.toLowerCase().indexOf(nome) === -1 || texto.length > nome.length + 12) continue;
    let alvo = node.parentElement;
    while (alvo && alvo.tagName !== 'TR' && alvo.tagName !== 'TABLE') alvo = alvo.parentElement;
    if (!alvo || !visivel(alvo)) continue;
    const expander = alvo.querySelector('.x-tree-expander');
    const destino = expander || alvo.querySelector('.x-tree-node-text') || alvo;
    destino.scrollIntoView({ block: 'center' });
    return destino;
  }
  for (const frame of doc.querySelectorAll('iframe')) {
    try {
      const achado = clicar(frame.contentDocument);
      if (achado) return achado;
    } catch (erro) {}
  }
  return '';
}
return clicar(document);
"""

JS_FECHAR_NOVIDADES = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const aba = [...document.querySelectorAll('.x-tab')].filter(visivel).find(
  (el) => limpar(el) === 'Novidades da Versão'
);
if (!aba) return '';
const fechar = aba.querySelector('.x-tab-close-btn');
if (fechar && visivel(fechar)) {
  fechar.click();
  return 'fechado';
}
return 'aberto';
"""

JS_EXPANDIR_NAVEGACAO = """
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const recolhida = [...document.querySelectorAll('.x-panel-header, .x-title-text, div, span')].filter(visivel).find((el) => {
  const texto = (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
  const retangulo = el.getBoundingClientRect();
  return texto === 'Navegação' && retangulo.left < 40 && retangulo.width < 40;
});
if (!recolhida) return '';
const painel = recolhida.closest('.x-panel') || recolhida.parentElement;
const expandir = (painel && painel.querySelector('.x-tool-expand-right, .x-tool-expand-left, .x-tool-img, .x-tool'))
  || recolhida;
expandir.click();
return 'expandido';
"""

JS_MENU_TEM_CONSULTAS = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 8 && retangulo.height > 8 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
return [...document.querySelectorAll('.x-tree-node-text, .x-grid-cell-inner')].some(
  (el) => visivel(el) && limpar(el) === 'Atendimento de Consultas'
);
"""

JS_ABRIR_MODULOS = """
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const botao = document.querySelector('#popoverId, a.icone-menu, a.fa-th');
if (botao && visivel(botao)) {
  botao.click();
  return 'aberto';
}
const candidatos = [...document.querySelectorAll('a, button, div, span, img')].filter((el) => {
  if (!visivel(el)) return false;
  const retangulo = el.getBoundingClientRect();
  return retangulo.top < 70 && retangulo.left < 70 && retangulo.width <= 48 && retangulo.height <= 48;
});
candidatos.sort((a, b) => a.getBoundingClientRect().left - b.getBoundingClientRect().left);
const alvo = candidatos[0];
if (!alvo) return '';
(alvo.closest('a, button, .x-btn') || alvo).click();
return 'aberto';
"""

JS_MODULOS_VISIVEIS = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 8 && retangulo.height > 8 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const textos = [...document.querySelectorAll('div, span, a')].filter(visivel).map(limpar);
return textos.indexOf('Alta Complexidade') !== -1 && textos.indexOf('Central de agendamento e regulação') !== -1;
"""

JS_CLICAR_MODULO_ATENDIMENTO = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 8 && retangulo.height > 8 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const paineis = [...document.querySelectorAll('div')].filter((painel) => {
  if (!visivel(painel)) return false;
  const texto = limpar(painel);
  return texto.indexOf('Alta Complexidade') !== -1
    && texto.indexOf('Atendimento') !== -1
    && texto.indexOf('Central de agendamento e regulação') !== -1
    && painel.getBoundingClientRect().top < 360;
});
paineis.sort((a, b) => limpar(a).length - limpar(b).length);
const painel = paineis[0];
if (!painel) return '';
const rotulo = [...painel.querySelectorAll('div, span, a, td')].filter(visivel).find(
  (el) => limpar(el) === 'Atendimento'
);
if (!rotulo) return '';
let alvo = rotulo;
for (let nivel = 0; nivel < 6 && alvo && alvo !== painel; nivel++) {
  const retangulo = alvo.getBoundingClientRect();
  if (retangulo.width >= 70 && retangulo.height >= 70) break;
  alvo = alvo.parentElement;
}
(alvo || rotulo).click();
return 'clicado';
"""

JS_TEXTOS_MENU = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 8 && retangulo.height > 8 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const vistos = new Set();
const textos = [];
for (const el of document.querySelectorAll('.x-tree-node-text, .x-grid-cell-inner')) {
  if (!visivel(el)) continue;
  const texto = limpar(el);
  if (!texto || vistos.has(texto)) continue;
  vistos.add(texto);
  textos.push(texto);
}
return textos;
"""

JS_FILTRAR_MENU = """
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 8 && retangulo.height > 8 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const nome = arguments[0];
const campos = [...document.querySelectorAll('input')].filter(visivel);
const campo = campos.find((item) => {
  const dica = (item.placeholder || item.getAttribute('data-placeholder') || '').toLowerCase();
  return dica.indexOf('programa') !== -1;
});
if (!campo) return null;
const id = (campo.id || '').replace('-inputEl', '');
const componente = window.Ext && Ext.getCmp ? Ext.getCmp(id) : null;
if (componente && componente.setValue) componente.setValue('');
else campo.value = '';
return campo;
"""

JS_ABRIR_PROGRAMA_EXT = """
const nome = (arguments[0] || '').toLowerCase();
try {
  if (!window.Ext || !Ext.ComponentQuery) return 'sem-ext';
  const paineis = Ext.ComponentQuery.query('treepanel, gridpanel');
  const relatos = [];
  for (const painel of paineis) {
    const raiz = painel.getRootNode && painel.getRootNode();
    if (!raiz || !raiz.cascadeBy) continue;
    const view = painel.getView && painel.getView();
    const elemento = view && view.getEl && view.getEl();
    if (!elemento || !elemento.dom || elemento.dom.getBoundingClientRect().width < 8) continue;
    raiz.cascadeBy((node) => {
      const texto = String((node.get && node.get('text')) || '').trim();
      if (texto.toLowerCase() !== nome || !node.get('leaf')) return;
      const linha = view.getNode && view.getNode(node);
      const alvo = linha && (linha.querySelector('.x-tree-node-text') || linha);
      if (!alvo) return;
      alvo.click();
      relatos.push(texto);
    });
  }
  return relatos.join(' || ') || ('paineis=' + paineis.length);
} catch (erro) {
  return String(erro);
}
"""

JS_CONFIRMAR_UNIDADE = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0 && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const janelas = [...document.querySelectorAll('.x-window, .x-message-box')].filter(visivel);
const unidade = janelas.find((janela) => limpar(janela).indexOf('Unidade de Saúde') !== -1);
if (!unidade) return '';
if (limpar(unidade).indexOf('Aguarde') !== -1) return 'aguardando';
const botao = [...unidade.querySelectorAll('a, span, button, div')].find(
  (el) => visivel(el) && limpar(el) === 'Confirmar'
);
if (!botao) return 'sem-botao';
botao.click();
return 'confirmado';
"""

JS_ABAS_ABERTAS = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
return [...document.querySelectorAll('.x-tab')].map(limpar).filter(Boolean);
"""

# Ids gerados pelo ExtJS. Mudam entre versões da tela; servem só como atalho.
ID_DATA_ATENDIMENTO = "O416_id-inputEl"
ID_BOTAO_CARREGAR = "O412_id-btnEl"

JS_CAMPO_DATA = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0
    && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
function ehRotuloData(texto) {
  return texto === 'Data:' || texto === 'Data' || texto === 'Data:*';
}
const nos = document.querySelectorAll('label, span, div');
for (const no of nos) {
  if (!ehRotuloData(limpar(no))) continue;
  let pai = no.parentElement;
  for (let nivel = 0; nivel < 6 && pai; nivel++) {
    const entradas = [...pai.querySelectorAll('input')].filter(
      (entrada) => entrada.type !== 'hidden' && visivel(entrada)
    );
    if (entradas.length === 1) return entradas[0];
    pai = pai.parentElement;
  }
}
return null;
"""

JS_BOTAO_CARREGAR = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0
    && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const nos = document.querySelectorAll('span, a, button, div');
for (const no of nos) {
  if (limpar(no) !== 'Carregar') continue;
  const botao = no.closest('.x-btn, button, a') || no;
  if (visivel(botao)) return botao;
}
return null;
"""

JS_CARREGANDO = """
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0
    && estilo.visibility !== 'hidden' && estilo.display !== 'none'
    && estilo.opacity !== '0';
}
const avisos = document.querySelectorAll('.x-mask-msg, .x-mask-msg-text, .x-mask');
for (const aviso of avisos) {
  if (!visivel(aviso)) continue;
  const texto = (aviso.innerText || aviso.textContent || '').replace(/\\s+/g, ' ').trim();
  if (texto.indexOf('Carregando') !== -1 || aviso.classList.contains('x-mask-msg')) return true;
}
return false;
"""

JS_ESTADO_TELA = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0
    && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const abas = [...document.querySelectorAll('.x-tab-inner')].filter(visivel).map(limpar);
const janelas = [...document.querySelectorAll('.x-window')].filter(visivel).map(
  (janela) => limpar(janela).slice(0, 120)
);
const grade = [...document.querySelectorAll('.x-grid')].some(
  (grid) => visivel(grid) && limpar(grid).indexOf('Nome do Usuário') !== -1
);
return JSON.stringify({abas: abas, janelas: janelas, grade: grade});
"""

JS_ABRIR_LINHA = """
const linha = arguments[0];
function disparar(tipo) {
  linha.dispatchEvent(new MouseEvent(tipo, {
    bubbles: true, cancelable: true, view: window, detail: 2, button: 0
  }));
}
disparar('mousedown');
disparar('mouseup');
disparar('click');
disparar('dblclick');
if (!(window.Ext && Ext.getCmp)) return 'dblclick';
let no = linha;
let painel = null;
while (no) {
  if (no.id) {
    const componente = Ext.getCmp(no.id);
    if (componente && (componente.getStore || componente.getView || componente.getSelectionModel)) {
      painel = componente;
      break;
    }
  }
  no = no.parentElement;
}
if (!painel) return 'dblclick-sem-painel';
const view = painel.getView ? painel.getView() : painel;
const store = (view.getStore && view.getStore()) || (painel.getStore && painel.getStore());
const recordId = linha.getAttribute('data-recordid');
let registro = null;
if (store && recordId) {
  registro = store.getByInternalId ? store.getByInternalId(recordId) : null;
  if (!registro && store.getById) registro = store.getById(recordId);
}
const indice = registro && store.indexOf ? store.indexOf(registro) : 0;
if (view.fireEvent) view.fireEvent('itemdblclick', view, registro, linha, indice, null);
if (painel !== view && painel.fireEvent) {
  painel.fireEvent('itemdblclick', view, registro, linha, indice, null);
  painel.fireEvent('rowdblclick', painel, registro, linha, indice, null);
}
return registro ? 'ext' : 'ext-sem-registro';
"""

JS_TEXTO_CONFIRMACAO = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0
    && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const janelas = [...document.querySelectorAll('.x-window, .x-message-box')].filter(visivel);
for (const janela of janelas) {
  const texto = limpar(janela);
  if (texto.indexOf('Deseja visualizar o registro') !== -1) return texto;
}
return '';
"""

JS_RESPONDER_CONFIRMACAO = """
const aceitar = arguments[0];
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const retangulo = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return retangulo.width > 0 && retangulo.height > 0
    && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const rotulo = aceitar ? 'Sim' : 'Não';
const janelas = [...document.querySelectorAll('.x-window, .x-message-box')].filter(visivel);
for (const janela of janelas) {
  if (limpar(janela).indexOf('Deseja visualizar o registro') === -1) continue;
  const botoes = [...janela.querySelectorAll('.x-btn, button, a, span')];
  for (const botao of botoes) {
    if (limpar(botao) !== rotulo) continue;
    const alvo = botao.closest('.x-btn, button, a') || botao;
    alvo.click();
    return true;
  }
}
return false;
"""

JS_DEFINIR_DATA = """
const entrada = arguments[0];
const valor = arguments[1];
const id = (entrada.id || '').replace(/-inputEl$/, '');
const componente = window.Ext && Ext.getCmp && Ext.getCmp(id);
if (componente && componente.setValue) {
  componente.setValue(valor);
  if (componente.validate) componente.validate();
  return (entrada.value || '').trim();
}
return '';
"""
