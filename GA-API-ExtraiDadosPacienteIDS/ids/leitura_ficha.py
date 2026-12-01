"""Leitura de data e hora na ficha aberta do IDS.

O IDS reaproveita a tela e conserva o input anterior, já vazio, com o mesmo id.
document.getElementById devolve esse input. A data e a hora precisam vir do
campo visível da ficha que está na frente.
"""

_SCRIPT_DATA_HORA = r"""
var idData = arguments[0];
var idHora = arguments[1];
var idAncora = arguments[2];

function limpo(valor) {
    return (valor == null ? '' : String(valor)).replace(/\s+/g, ' ').trim();
}

function utilizavel(valor) {
    var texto = limpo(valor);
    if (!texto || texto.indexOf('_') >= 0) {
        return '';
    }
    if (texto === '[object Object]') {
        return '';
    }
    return texto;
}

function visivel(no) {
    var atual = no;
    while (atual && atual.nodeType === 1) {
        var classe = typeof atual.className === 'string' ? atual.className : '';
        if (
            classe.indexOf('x-hide-display') >= 0 ||
            classe.indexOf('x-hidden-display') >= 0 ||
            classe.indexOf('x-hide-offsets') >= 0 ||
            classe.indexOf('x-hidden-offsets') >= 0
        ) {
            return false;
        }
        var estilo = window.getComputedStyle(atual);
        if (estilo.display === 'none' || estilo.visibility === 'hidden') {
            return false;
        }
        atual = atual.parentElement;
    }
    var caixa = no.getBoundingClientRect();
    return caixa.width > 0 && caixa.height > 0;
}

function normalizar(texto) {
    return limpo(texto)
        .toLowerCase()
        .replace(/[áàâã]/g, 'a')
        .replace(/[éê]/g, 'e')
        .replace(/í/g, 'i')
        .replace(/[óôõ]/g, 'o')
        .replace(/ú/g, 'u')
        .replace(/:$/, '')
        .trim();
}

function recortar(texto, tipo) {
    var conteudo = utilizavel(texto);
    if (!conteudo) {
        return '';
    }
    var data = conteudo.match(/\d{2}\/\d{2}\/\d{4}/);
    var hora = conteudo.match(/\d{2}:\d{2}(?::\d{2})?/);
    if (tipo === 'data' && data) {
        return data[0];
    }
    if (tipo === 'hora' && hora) {
        return hora[0];
    }
    return conteudo;
}

function formatarData(data, tipo) {
    function dois(numero) {
        return (numero < 10 ? '0' : '') + numero;
    }
    if (tipo === 'hora') {
        return dois(data.getHours()) + ':' + dois(data.getMinutes()) + ':' + dois(data.getSeconds());
    }
    return dois(data.getDate()) + '/' + dois(data.getMonth() + 1) + '/' + data.getFullYear();
}

function textoNo(no) {
    if (!no) {
        return '';
    }
    var valor = utilizavel(no.value);
    if (valor) {
        return valor;
    }
    if (no.getAttribute) {
        valor = utilizavel(no.getAttribute('value'));
        if (valor) {
            return valor;
        }
    }
    var tag = (no.tagName || '').toLowerCase();
    if (tag !== 'input' && tag !== 'textarea') {
        return utilizavel(no.textContent);
    }
    return '';
}

function valorComponente(cmp, tipo) {
    if (!cmp) {
        return '';
    }
    try {
        if (typeof cmp.getRawValue === 'function') {
            var bruto = cmp.getRawValue();
            if (bruto && Object.prototype.toString.call(bruto) === '[object Date]' && !isNaN(bruto.getTime())) {
                return formatarData(bruto, tipo);
            }
            bruto = recortar(bruto, tipo);
            if (bruto) {
                return bruto;
            }
        }
    } catch (erro) {}
    try {
        if (typeof cmp.getValue !== 'function') {
            return '';
        }
        var atual = cmp.getValue();
        if (
            atual &&
            Object.prototype.toString.call(atual) === '[object Date]' &&
            !isNaN(atual.getTime())
        ) {
            return formatarData(atual, tipo);
        }
        return recortar(atual, tipo);
    } catch (erroValor) {
        return '';
    }
}

function janelaDe(no) {
    var atual = no;
    while (atual && atual !== document.body) {
        var classe = typeof atual.className === 'string' ? atual.className : '';
        if (classe.indexOf('x-window') >= 0) {
            return atual;
        }
        atual = atual.parentElement;
    }
    return null;
}

function formularioAberto() {
    var nos = document.querySelectorAll('[id="' + idAncora + '"]');
    for (var i = nos.length - 1; i >= 0; i--) {
        if (visivel(nos[i])) {
            return janelaDe(nos[i]);
        }
    }
    return null;
}

function valorPorId(formulario, id, tipo) {
    var raiz = formulario || document;
    var nos = raiz.querySelectorAll('[id="' + id + '"]');
    var escolhido = '';
    for (var i = 0; i < nos.length; i++) {
        if (!visivel(nos[i])) {
            continue;
        }
        var texto = recortar(textoNo(nos[i]), tipo);
        if (texto) {
            escolhido = texto;
        }
    }
    if (escolhido) {
        return escolhido;
    }
    if (!window.Ext || !Ext.getCmp) {
        return '';
    }
    var cmp = Ext.getCmp(id.replace(/-inputEl$/, ''));
    var elemento = cmp && ((cmp.inputEl && cmp.inputEl.dom) || (cmp.el && cmp.el.dom));
    if (!cmp || (formulario && elemento && !formulario.contains(elemento))) {
        return '';
    }
    if (elemento && !visivel(elemento)) {
        return '';
    }
    return valorComponente(cmp, tipo);
}

function rotuloCombina(rotulo, tipo) {
    if (!rotulo) {
        return false;
    }
    if (tipo === 'data') {
        if (rotulo.indexOf('nasc') >= 0 || rotulo.indexOf('idade') >= 0) {
            return false;
        }
        return (
            rotulo === 'data' ||
            rotulo === 'dt' ||
            rotulo === 'dt.' ||
            rotulo === 'data atendimento' ||
            rotulo === 'data do atendimento' ||
            rotulo === 'dt atendimento' ||
            rotulo === 'dt. atendimento'
        );
    }
    return (
        rotulo === 'hora' ||
        rotulo === 'horario' ||
        rotulo === 'hr' ||
        rotulo === 'hora atendimento' ||
        rotulo === 'horario atendimento'
    );
}

function valorPorRotulo(formulario, tipo) {
    if (!formulario) {
        return '';
    }
    var itens = formulario.querySelectorAll('.x-form-item, .x-field');
    for (var i = 0; i < itens.length; i++) {
        var item = itens[i];
        if (item.querySelector('.x-form-item, .x-field')) {
            continue;
        }
        var rotuloEl = item.querySelector('.x-form-item-label-text, label');
        if (!rotuloCombina(normalizar(rotuloEl ? rotuloEl.textContent : ''), tipo)) {
            continue;
        }
        var entrada = item.querySelector('input, textarea');
        var texto = recortar(textoNo(entrada), tipo);
        if (texto) {
            return texto;
        }
        if (entrada && window.Ext && Ext.getCmp && entrada.id) {
            texto = valorComponente(Ext.getCmp(entrada.id.replace(/-inputEl$/, '')), tipo);
            if (texto) {
                return texto;
            }
        }
    }
    return '';
}

function valorUnicoTipo(formulario, tipo) {
    if (!formulario || !window.Ext || !Ext.ComponentQuery) {
        return '';
    }
    var xtype = tipo === 'hora' ? 'timefield' : 'datefield';
    var lista = Ext.ComponentQuery.query(xtype);
    var achados = [];
    for (var i = 0; i < lista.length; i++) {
        var cmp = lista[i];
        var elemento = (cmp.inputEl && cmp.inputEl.dom) || (cmp.el && cmp.el.dom);
        if (!elemento || !formulario.contains(elemento) || !visivel(elemento)) {
            continue;
        }
        var texto = valorComponente(cmp, tipo);
        if (texto) {
            achados.push(texto);
        }
    }
    return achados.length === 1 ? achados[0] : '';
}

function ler(formulario, id, tipo) {
    return valorPorId(formulario, id, tipo) || valorPorRotulo(formulario, tipo) || valorUnicoTipo(formulario, tipo) || '';
}

var formulario = formularioAberto();
var data = ler(formulario, idData, 'data');
var hora = ler(formulario, idHora, 'hora');
if (!data || !hora) {
    return null;
}
return {ds_data: data, ds_hora: hora};
"""


def ler_data_hora(navegador, id_data, id_hora, id_ancora):
    achado = navegador.execute_script(_SCRIPT_DATA_HORA, id_data, id_hora, id_ancora)
    if not achado:
        return None
    data = (achado.get("ds_data") or "").strip()
    hora = (achado.get("ds_hora") or "").strip()
    if not data or not hora:
        return None
    return {"ds_data": data, "ds_hora": hora}
