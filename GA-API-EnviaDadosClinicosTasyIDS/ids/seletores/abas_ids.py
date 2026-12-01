# Abas vistas no atendimento, depois do duplo clique na lista.
# Só Geral, Dados Clínicos e Encaminham. são clicadas nesta etapa.
ABA_GERAL = "Geral"
ABA_DADOS_CLINICOS = "Dados Clínicos"
ABA_SAIDA = "Saída do Atendimento"
ABA_ENCAMINHAMENTOS = "Encaminham."

ABAS_VISIVEIS = (
    ABA_GERAL,
    "Triagem",
    ABA_DADOS_CLINICOS,
    "Result. Exames",
    "Planos Cuidad.",
    "Proced. Realiz.",
    "Prescr. Medic.",
    "Requisição de Exames",
    "Saída do Atendimento",
    ABA_ENCAMINHAMENTOS,
    "Rede de Proteção",
)

ROTULOS_DADOS_CLINICOS = (
    "Queixas Principais",
    "Relevâncias Clínicas",
    "Anamnese e HDA",
)

COLUNAS_ENCAMINHAMENTO = (
    "Esp.",
    "Descrição da Especialidade",
    "CID",
    "Descrição da CID",
    "Urgência",
    "Data de retorno",
)

JS_UTIL_ABA = """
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
function combina(valor, criterio) {
  if (!valor) return false;
  if (criterio.contem) {
    return valor.toLocaleLowerCase().indexOf(String(criterio.contem).toLocaleLowerCase()) !== -1;
  }
  return valor === criterio.texto;
}
function abas() {
  return [...document.querySelectorAll('.x-tab')].filter(visivel);
}
"""

JS_CLICAR_ABA = JS_UTIL_ABA + """
const criterio = arguments[0];
let escolhida = null;
for (const aba of abas()) {
  const valor = limpar(aba);
  if (!combina(valor, criterio)) continue;
  if (!escolhida || valor.length < escolhida.valor.length) escolhida = {aba: aba, valor: valor};
}
if (!escolhida) return '';
escolhida.aba.click();
return escolhida.valor;
"""

JS_ABA_ATIVA = JS_UTIL_ABA + """
const criterio = arguments[0];
function marcada(aba) {
  const classe = aba.className || '';
  return classe.indexOf('x-tab-active') !== -1
    || classe.indexOf('x-tab-pressed') !== -1
    || aba.getAttribute('aria-selected') === 'true';
}
return abas().some((aba) => marcada(aba) && combina(limpar(aba), criterio));
"""

JS_CLICAR_ABA_PACIENTE = JS_UTIL_ABA + """
const nome = String(arguments[0] || '');
function titulo(valor) {
  const baixo = valor.toLocaleLowerCase();
  if (baixo.indexOf(nome.toLocaleLowerCase()) === -1) return false;
  if (valor.length > 220) return false;
  return /\\d{5,}/.test(valor) || /\\d{2}\\/\\d{2}\\/\\d{4}/.test(valor);
}
let escolhida = null;
for (const el of document.querySelectorAll('span, a, div, td, button')) {
  if (!visivel(el)) continue;
  const valor = limpar(el);
  if (!titulo(valor)) continue;
  if (!escolhida || valor.length < escolhida.valor.length) {
    escolhida = {el: el, valor: valor};
  }
}
if (!escolhida) return null;
escolhida.el.click();
return {
  valor: escolhida.valor,
  tag: escolhida.el.tagName,
  classe: String(escolhida.el.className || '').slice(0, 120)
};
"""

JS_LISTAR_ABAS = JS_UTIL_ABA + """
return abas().map((aba) => limpar(aba)).filter(Boolean);
"""

JS_ROTULOS_VISIVEIS = """
const procurados = arguments[0];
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
const textos = new Set(
  [...document.querySelectorAll('span, label, div')].filter(visivel).map(limpar)
);
return procurados.filter((rotulo) => textos.has(rotulo));
"""

JS_GRADE_ENCAMINHAMENTOS = """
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
const grades = [...document.querySelectorAll('.x-grid')].filter(
  (grade) => visivel(grade) && limpar(grade).indexOf('Descrição da Especialidade') !== -1
);
if (!grades.length) return null;
const grade = grades[0];
const cabecalhos = [...grade.querySelectorAll('.x-column-header-text')].map(limpar).filter(Boolean);
const linhas = [...grade.querySelectorAll('table.x-grid-item')].filter(visivel).map((linha) => {
  return [...linha.querySelectorAll('td')].map((celula) => limpar(celula)).filter(Boolean);
});
return {cabecalhos: cabecalhos, linhas: linhas};
"""

JS_ABRIR_LISTA_COMBO = """
const campo = arguments[0];
const digitado = String(arguments[1] || '');
campo.focus();
const item = campo.closest('.x-form-item') || campo.parentElement;
const gatilho = item && [...item.querySelectorAll('.x-form-trigger, .x-form-arrow-trigger')].find((el) => {
  const caixa = el.getBoundingClientRect();
  return caixa.width > 0 && caixa.height > 0;
});
const id = (campo.id || '').replace(/-inputEl$/, '');
const componente = window.Ext && Ext.getCmp ? Ext.getCmp(id) : null;
if (componente && componente.doQuery) componente.doQuery(digitado, true, false);
else if (gatilho) gatilho.click();
return (campo.value || '') + (componente ? ' ext' : '');
"""

JS_TEXTOS_LISTA = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
return [...document.querySelectorAll('.x-boundlist-item')].filter((el) => {
  const caixa = el.getBoundingClientRect();
  return caixa.width > 0 && caixa.height > 0;
}).map(limpar).filter(Boolean).slice(0, 20);
"""

JS_SELECIONAR_COMBO = """
const campo = arguments[0];
const texto = String(arguments[1] || '').toLowerCase();
const id = (campo.id || '').replace(/-inputEl$/, '');
const componente = window.Ext && Ext.getCmp ? Ext.getCmp(id) : null;
if (!componente || !componente.getStore) return 'sem-componente';
const loja = componente.getStore();
let escolhido = null;
if (loja.each) {
  loja.each((item) => {
    const dados = item.data || {};
    const junto = Object.keys(dados).map((chave) => String(dados[chave] || '')).join(' ').toLowerCase();
    if (junto.indexOf(texto) !== -1) escolhido = item;
  });
}
if (!escolhido) return 'aguardando ' + (loja.getCount ? loja.getCount() : 0);
if (componente.select) componente.select(escolhido);
else componente.setValue(escolhido.get(componente.valueField));
if (componente.collapse) componente.collapse();
return 'selecionou ' + (componente.getRawValue ? componente.getRawValue() : '');
"""

JS_CAMPO_POPUP = """
const rotulo = String(arguments[0] || '');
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
function combina(valor) {
  const texto = valor.replace(/:$/, '').trim().toLocaleLowerCase();
  return texto === rotulo.toLocaleLowerCase();
}
const janelas = [...document.querySelectorAll('.x-window')].filter((janela) => {
  if (!visivel(janela)) return false;
  const botoes = [...janela.querySelectorAll('.x-btn')].map(limpar);
  return botoes.indexOf('Gravar e Fechar') !== -1;
});
if (!janelas.length) return null;
const janela = janelas[janelas.length - 1];
const alvos = [...janela.querySelectorAll('label, span')].filter(
  (el) => visivel(el) && combina(limpar(el))
);
for (const alvo of alvos) {
  let pai = alvo.parentElement;
  for (let nivel = 0; nivel < 6 && pai && janela.contains(pai); nivel++) {
    const entradas = [...pai.querySelectorAll('input, textarea')].filter(
      (entrada) => entrada.type !== 'hidden' && visivel(entrada)
    );
    if (entradas.length === 1) return entradas[0];
    pai = pai.parentElement;
  }
}
return null;
"""

JS_CLICAR_INCLUIR_PAINEL = """
const tituloPainel = arguments[0];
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
const titulos = [...document.querySelectorAll('span, div, label')].filter(
  (el) => visivel(el) && limpar(el) === tituloPainel
);
const incluir = [...document.querySelectorAll('.x-btn, button, a')].filter(
  (botao) => visivel(botao) && limpar(botao) === 'Incluir'
);
for (const titulo of titulos) {
  const origem = titulo.getBoundingClientRect();
  let escolhido = null;
  let distancia = 9999;
  for (const botao of incluir) {
    const retangulo = botao.getBoundingClientRect();
    const perto = Math.abs(retangulo.top - origem.top) < 90;
    const alinhado = Math.abs(retangulo.left - origem.left) < 180;
    const atual = Math.abs(retangulo.top - origem.bottom) + Math.abs(retangulo.left - origem.left);
    if (perto && alinhado && atual < distancia) {
      escolhido = botao;
      distancia = atual;
    }
  }
  if (escolhido) {
    escolhido.click();
    return true;
  }
}
return false;
"""

JS_LER_JANELA = """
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
const janelas = [...document.querySelectorAll('.x-window')].filter((janela) => {
  if (!visivel(janela)) return false;
  const botoes = [...janela.querySelectorAll('.x-btn')].map(limpar);
  return botoes.indexOf('Gravar e Fechar') !== -1 && botoes.indexOf('Fechar') !== -1;
});
if (!janelas.length) return null;
const janela = janelas[janelas.length - 1];
const titulo = limpar(janela.querySelector('.x-title-text, .x-window-header') || janela).slice(0, 80);
const rotulos = [...new Set(
  [...janela.querySelectorAll('label, span')].filter(visivel).map(limpar).filter(
    (texto) => texto && texto.length < 50 && texto !== titulo
  )
)];
const botoes = [...new Set(
  [...janela.querySelectorAll('.x-btn')].filter(visivel).map(limpar).filter(Boolean)
)];
return {titulo: titulo, rotulos: rotulos, botoes: botoes};
"""

JS_FECHAR_JANELA = """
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
function clicarTexto(raiz, texto) {
  const botao = [...raiz.querySelectorAll('.x-btn, button, a, span')].find(
    (el) => visivel(el) && limpar(el) === texto
  );
  if (!botao) return false;
  (botao.closest('.x-btn, button, a') || botao).click();
  return true;
}
const janelas = [...document.querySelectorAll('.x-window, .x-message-box')].filter(visivel);
const aviso = janelas.find((janela) => {
  const texto = limpar(janela);
  return texto.indexOf('Não') !== -1 && (texto.indexOf('altera') !== -1 || texto.indexOf('salv') !== -1 || texto.indexOf('descart') !== -1);
});
if (aviso && clicarTexto(aviso, 'Não')) return 'descartou';
const popup = [...document.querySelectorAll('.x-window')].filter(visivel).find((janela) => {
  const botoes = [...janela.querySelectorAll('.x-btn')].map(limpar);
  return botoes.indexOf('Gravar e Fechar') !== -1 && botoes.indexOf('Fechar') !== -1;
});
if (!popup) return 'sem-janela';
if (clicarTexto(popup, 'Fechar')) return 'fechou';
return 'sem-fechar';
"""

JS_TEXTO_CAIXA = """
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
const caixas = [...document.querySelectorAll('.x-message-box, .x-window')].filter((janela) => {
  if (!visivel(janela)) return false;
  const texto = limpar(janela).toLowerCase();
  return texto.indexOf('lista de espera') !== -1
    || texto.indexOf('imprimir documentos') !== -1
    || texto.indexOf('documentos da lista') !== -1
    || texto.indexOf('justificativa de altera') !== -1;
});
if (!caixas.length) return '';
const mensagem = [...caixas].reverse().find(
  (caixa) => String(caixa.className || '').indexOf('x-message-box') !== -1
);
return limpar(mensagem || caixas[caixas.length - 1]).slice(0, 600);
"""

JS_CLICAR_BOTAO_NO_TEXTO = """
const contem = String(arguments[0] || '').toLowerCase();
const textoBotao = String(arguments[1] || '');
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
const janelas = [...document.querySelectorAll('.x-message-box, .x-window')].filter((janela) => {
  return visivel(janela) && limpar(janela).toLowerCase().indexOf(contem) !== -1;
});
const mensagem = [...janelas].reverse().find(
  (janela) => String(janela.className || '').indexOf('x-message-box') !== -1
);
const janela = mensagem || janelas[janelas.length - 1];
if (!janela) return 'sem-janela';
const botao = [...janela.querySelectorAll('.x-btn, button, a, span')].find(
  (el) => visivel(el) && limpar(el) === textoBotao
);
if (!botao) return 'sem-botao';
(botao.closest('.x-btn, button, a') || botao).click();
return 'clicou';
"""

JS_CLICAR_GRAVAR_RODAPE = """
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
const botoes = [...document.querySelectorAll('.x-btn, button, a')].filter((botao) => {
  return visivel(botao) && limpar(botao) === 'Gravar';
});
if (!botoes.length) return 'sem-botao';
botoes.sort((a, b) => b.getBoundingClientRect().top - a.getBoundingClientRect().top);
botoes[0].click();
return 'clicou';
"""

JS_CLICAR_INCLUIR_REGULACAO = """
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
const incluir = [...document.querySelectorAll('.x-btn, button, a')].filter(
  (botao) => visivel(botao) && limpar(botao) === 'Incluir'
);
if (incluir.length) {
  incluir.sort((a, b) => b.getBoundingClientRect().top - a.getBoundingClientRect().top);
  incluir[0].click();
  return 'clicou';
}
for (const botao of incluir) {
  let pai = botao.parentElement;
  for (let nivel = 0; nivel < 8 && pai; nivel++) {
    const nomes = [...pai.querySelectorAll('.x-btn')].filter(visivel).map(limpar);
    const bloco = nomes.indexOf('Cancelar') !== -1
      && nomes.indexOf('Incluir') !== -1
      && nomes.indexOf('Excluir') === -1
      && nomes.indexOf('Gravar') === -1;
    if (bloco) {
      botao.click();
      return 'clicou';
    }
    pai = pai.parentElement;
  }
}
return 'sem-incluir';
"""

JS_CLICAR_SALVAR = """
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
const botao = [...document.querySelectorAll('.x-btn, button, a')].find(
  (el) => visivel(el) && limpar(el).indexOf('Salvar') !== -1
);
if (!botao) return 'sem-salvar';
botao.click();
return 'clicou';
"""

JS_ESTADO_SAIDA = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const caixa = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return caixa.width > 0 && caixa.height > 0
    && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const linhas = [...document.querySelectorAll('table.x-grid-item')].filter((item) => {
  if (!visivel(item)) return false;
  const texto = limpar(item).toUpperCase();
  return texto.indexOf('SEM ENCAMINHAMENTO') !== -1 || texto.indexOf('ENCAMINHADO') !== -1;
});
if (!linhas.length) return 'sem-linha';
const texto = limpar(linhas[linhas.length - 1]).toUpperCase();
if (texto.indexOf('SEM ENCAMINHAMENTO') !== -1) return 'sem-encaminhamento';
return 'encaminhado';
"""

JS_CLICAR_EDITAR_SAIDA = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
}
function visivel(el) {
  if (!el) return false;
  const caixa = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return caixa.width > 0 && caixa.height > 0
    && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const linhas = [...document.querySelectorAll('table.x-grid-item')].filter((item) => {
  if (!visivel(item)) return false;
  return limpar(item).toUpperCase().indexOf('ENCAMINHADO') !== -1
    && limpar(item).toUpperCase().indexOf('SEM ENCAMINHAMENTO') === -1;
});
if (!linhas.length) return 'sem-linha';
const linha = linhas[linhas.length - 1];
const icone = [...linha.querySelectorAll('.x-action-col-icon, img, a, div, span')].find((el) => {
  if (!visivel(el)) return false;
  const dica = ((el.getAttribute('data-qtip') || '') + ' ' + (el.getAttribute('title') || '')).toLowerCase();
  const caixa = el.getBoundingClientRect();
  const acao = String(el.className || '').indexOf('action') !== -1;
  return dica.indexOf('edit') !== -1 || dica.indexOf('alter') !== -1
    || (acao && caixa.width > 0 && caixa.width < 28 && caixa.height < 28);
});
(icone || linha).click();
return icone ? 'clicou-icone' : 'clicou-linha';
"""

JS_CAMPO_SAIDA = """
function visivel(el) {
  if (!el) return false;
  const caixa = el.getBoundingClientRect();
  const estilo = window.getComputedStyle(el);
  return caixa.width > 0 && caixa.height > 0
    && estilo.visibility !== 'hidden' && estilo.display !== 'none';
}
const entradas = [...document.querySelectorAll('input')].filter((entrada) => {
  if (entrada.type === 'hidden' || entrada.type === 'checkbox' || !visivel(entrada)) return false;
  const valor = String(entrada.value || '').toUpperCase();
  return valor.indexOf('ENCAMINHADO') !== -1 || valor === '38' || valor.indexOf('98') === 0;
});
if (!entradas.length) return null;
entradas.sort((a, b) => b.getBoundingClientRect().top - a.getBoundingClientRect().top);
return entradas[0];
"""

JS_CAMPO_ROTULO = """
const rotulo = String(arguments[0] || '');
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
function combina(valor) {
  return valor.replace(/:$/, '').trim().toLocaleLowerCase() === rotulo.toLocaleLowerCase();
}
const alvos = [...document.querySelectorAll('label, span, div')].filter(
  (el) => visivel(el) && combina(limpar(el))
);
for (const alvo of alvos) {
  let pai = alvo.parentElement;
  for (let nivel = 0; nivel < 8 && pai; nivel++) {
    const entradas = [...pai.querySelectorAll('input, textarea')].filter(
      (entrada) => entrada.type !== 'hidden' && entrada.type !== 'checkbox' && visivel(entrada)
    );
    if (entradas.length === 1) return entradas[0];
    pai = pai.parentElement;
  }
}
return null;
"""

JS_DEFINIR_TEXTO = """
const campo = arguments[0];
const valor = String(arguments[1] || '');
const id = (campo.id || '').replace(/-inputEl$/, '');
const componente = window.Ext && Ext.getCmp ? Ext.getCmp(id) : null;
if (componente && componente.setValue) {
  componente.setValue(valor);
  if (componente.validate) componente.validate();
} else {
  campo.value = valor;
}
campo.dispatchEvent(new Event('input', {bubbles: true}));
campo.dispatchEvent(new Event('change', {bubbles: true}));
const atual = componente && componente.getValue ? componente.getValue() : campo.value;
return String(atual || '');
"""

JS_PREENCHER_ANAMNESE = """
const texto = String(arguments[0] || '');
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
const titulo = [...document.querySelectorAll('span, label, div')].find(
  (el) => visivel(el) && limpar(el) === 'Anamnese e HDA'
);
let campo = null;
if (titulo) {
  let pai = titulo.parentElement;
  for (let nivel = 0; nivel < 8 && pai; nivel++) {
    const areas = [...pai.querySelectorAll('textarea')].filter(visivel);
    if (areas.length) {
      campo = areas[areas.length - 1];
      break;
    }
    pai = pai.parentElement;
  }
}
if (!campo) {
  const areas = [...document.querySelectorAll('textarea')].filter(visivel);
  areas.sort((a, b) => b.getBoundingClientRect().height - a.getBoundingClientRect().height);
  campo = areas[0] || null;
}
if (!campo) return '';
const id = (campo.id || '').replace(/-inputEl$/, '');
const componente = window.Ext && Ext.getCmp ? Ext.getCmp(id) : null;
if (componente && componente.setValue) componente.setValue(texto);
else campo.value = texto;
campo.dispatchEvent(new Event('input', {bubbles: true}));
campo.dispatchEvent(new Event('change', {bubbles: true}));
const atual = componente && componente.getValue ? componente.getValue() : campo.value;
return String(atual || '');
"""

JS_GARANTIR_CAIXA = """
const rotulo = String(arguments[0] || '');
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
const alvos = [...document.querySelectorAll('label, span')].filter(
  (el) => visivel(el) && limpar(el).replace(/:$/, '') === rotulo
);
for (const alvo of alvos) {
  let pai = alvo.parentElement;
  for (let nivel = 0; nivel < 6 && pai; nivel++) {
    const caixa = [...pai.querySelectorAll('input')].find(
      (entrada) => entrada.type === 'checkbox' || entrada.getAttribute('role') === 'checkbox'
    );
    if (!caixa) {
      pai = pai.parentElement;
      continue;
    }
    const id = (caixa.id || '').replace(/-inputEl$/, '');
    const componente = window.Ext && Ext.getCmp ? Ext.getCmp(id) : null;
    const marcado = componente && componente.getValue ? !!componente.getValue() : !!caixa.checked;
    if (marcado) return 'ja-marcado';
    if (componente && componente.setValue) componente.setValue(true);
    else caixa.click();
    return 'marcou';
  }
}
return 'sem-caixa';
"""

JS_PAGINA_CONTEM = """
const texto = String(arguments[0] || '').toLowerCase();
const corpo = (document.body && document.body.innerText) || '';
return corpo.toLowerCase().indexOf(texto) !== -1;
"""

JS_ROTULOS_CURTOS = """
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
return [...new Set(
  [...document.querySelectorAll('label, span')].filter(visivel).map(limpar).filter(
    (texto) => texto && texto.length < 40
  )
)].slice(0, 80);
"""
