import logging
from time import sleep, time

from ids.excecoes import ErroTelaIdsNaoMapeada
from ids.seletores.atendimento_ids import JS_ABRIR_MODULOS, JS_MODULOS_VISIVEIS

JS_CLICAR_MODULO_REGULACAO = """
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
    && texto.indexOf('Central de agendamento e regulação') !== -1
    && painel.getBoundingClientRect().top < 360;
});
paineis.sort((a, b) => limpar(a).length - limpar(b).length);
const painel = paineis[0];
if (!painel) return '';
const rotulo = [...painel.querySelectorAll('div, span, a, td')].filter(visivel).find(
  (el) => limpar(el) === 'Central de agendamento e regulação'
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

JS_TEM_AGENDAMENTOS = """
function limpar(el) {
  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim().toLowerCase();
}
const textos = [...document.querySelectorAll('a, span, div, li')].map(limpar);
return textos.some((texto) => texto === 'agendamentos e autorizações' || texto === 'agendamentos e autorizacoes');
"""


class CadastroExamesIds:
    """Abre a Central de Agendamentos uma vez e percorre os exames da fila."""

    def __init__(self, sessao):
        self.sessao = sessao
        self.modulo_aberto = False

    def abrir_modulo(self):
        navegador = self.sessao.navegador
        navegador.execute_script(JS_ABRIR_MODULOS)
        if not _esperar(lambda: navegador.execute_script(JS_MODULOS_VISIVEIS), 12):
            raise ErroTelaIdsNaoMapeada(
                "O painel de módulos do IDS não abriu para a fase de exames."
            )
        if navegador.execute_script(JS_CLICAR_MODULO_REGULACAO) != "clicado":
            raise ErroTelaIdsNaoMapeada(
                "O módulo Central de Agendamentos e Regulação não apareceu."
            )
        sleep(3)
        if not navegador.execute_script(JS_TEM_AGENDAMENTOS):
            raise ErroTelaIdsNaoMapeada(
                "Este usuário do IDS não abre Agendamentos e autorizações."
            )
        self.modulo_aberto = True
        logging.info(
            "Módulo de exames aberto uma vez. Os pacientes desta fase usam a mesma sessão."
        )

    def preparar(self, evolucao):
        if not self.modulo_aberto:
            raise ErroTelaIdsNaoMapeada("A fase de exames começou sem o módulo aberto.")
        logging.info(
            "Exames do atendimento %s nesta fase: %s.",
            evolucao.chave_origem,
            len(evolucao.exames),
        )
        for exame in evolucao.exames:
            logging.info(
                "Exame %s %s lado %s.",
                exame.codigo or "-",
                exame.descricao or "-",
                exame.lado_texto or exame.lado or "-",
            )


def _esperar(condicao, segundos):
    limite = time() + segundos
    while time() < limite:
        if condicao():
            return True
        sleep(0.4)
    return False
