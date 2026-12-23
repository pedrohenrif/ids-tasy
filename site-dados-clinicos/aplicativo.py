import logging
import os
import secrets
from functools import wraps

from datetime import datetime, timedelta

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from configuracao.carregador_credenciais import CarregadorCredenciais
from fila.postgresql.repositorio_fila import RepositorioFila
from fila.trava import TravaExecucao
from orquestrador import Orquestrador

ROTULOS = {
    "extraido": "Na fila",
    "pronto": "Pronto",
    "gravando": "Gravando",
    "gravado_ids": "Gravado no IDS",
    "exames": "Aguardando exames",
    "gravando_exames": "Gravando exames",
    "exames_gravados": "Exames no IDS",
    "finalizado": "Finalizado",
    "erro": "Erro",
}


def criar_aplicativo(diretorio_credenciais, diretorio_logs):
    aplicativo = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__), "templates"),
        static_folder=os.path.join(os.path.dirname(__file__), "static"),
    )
    aplicativo.secret_key = _segredo(diretorio_logs)
    aplicativo.config["DIRETORIO_CREDENCIAIS"] = diretorio_credenciais
    aplicativo.config["DIRETORIO_LOGS"] = diretorio_logs

    def acesso():
        return CarregadorCredenciais(diretorio_credenciais).obter(
            "portal",
            ("usuario", "senha"),
        )

    def repositorio():
        fila = RepositorioFila(diretorio_credenciais)
        fila.garantir_estrutura()
        return fila

    def login_obrigatorio(funcao):
        @wraps(funcao)
        def interno(*args, **kwargs):
            if not session.get("portal"):
                return redirect(url_for("login"))
            return funcao(*args, **kwargs)

        return interno

    @aplicativo.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            informado = acesso()
            usuario = (request.form.get("usuario") or "").strip()
            senha = request.form.get("senha") or ""
            if usuario == informado["usuario"] and senha == informado["senha"]:
                session["portal"] = True
                session["csrf"] = secrets.token_hex(16)
                return redirect(url_for("pacientes"))
            flash("Usuário ou senha do portal incorretos.")
        return render_template("login.html")

    @aplicativo.route("/sair")
    def sair():
        session.clear()
        return redirect(url_for("login"))

    @aplicativo.route("/")
    @login_obrigatorio
    def pacientes():
        fila = repositorio()
        filtros = _filtros_pacientes(request.args)
        itens = fila.listar_fila_portal(filtros)
        medicos = _medicos_filtro(fila)
        return render_template(
            "pacientes.html",
            itens=itens,
            filtros=filtros,
            medicos=medicos,
            resumo=fila.resumir_fila(),
            rotulos=ROTULOS,
        )

    @aplicativo.route("/logs")
    @login_obrigatorio
    def logs():
        filtros = _filtros_logs(request.args)
        return render_template(
            "logs.html",
            itens=repositorio().listar_logs_portal(filtros),
            filtros=filtros,
        )

    @aplicativo.route("/medicos")
    @login_obrigatorio
    def medicos():
        return render_template(
            "medicos.html",
            medicos=repositorio().listar_medicos_portal(),
        )

    @aplicativo.route("/medicos/novo", methods=["GET", "POST"])
    @login_obrigatorio
    def medico_novo():
        return _formulario_medico(None)

    @aplicativo.route("/medicos/<cd_medico>", methods=["GET", "POST"])
    @login_obrigatorio
    def medico_editar(cd_medico):
        atual = repositorio().obter_medico(cd_medico)
        if not atual:
            flash("Médico não encontrado.")
            return redirect(url_for("medicos"))
        return _formulario_medico(atual)

    @aplicativo.route("/medicos/<cd_medico>/ativo", methods=["POST"])
    @login_obrigatorio
    def medico_ativo(cd_medico):
        _exigir_csrf()
        ativo = request.form.get("ie_ativo") == "1"
        repositorio().definir_medico_ativo(cd_medico, ativo)
        flash("Situação do médico atualizada.")
        return redirect(url_for("medicos"))

    @aplicativo.route("/extrair", methods=["POST"])
    @login_obrigatorio
    def extrair():
        _exigir_csrf()
        try:
            with TravaExecucao(diretorio_logs):
                Orquestrador(diretorio_credenciais, diretorio_logs).extrair()
            flash("Extração concluída. A fila foi atualizada.")
        except Exception as erro:
            logging.error("Falha na extração pelo portal: %s", erro)
            flash(str(erro))
        return redirect(url_for("pacientes"))

    @aplicativo.route("/integrar", methods=["GET", "POST"])
    @login_obrigatorio
    def integrar():
        resultado = None
        if request.method == "POST":
            _exigir_csrf()
            identificador = (request.form.get("atendimento") or "").strip()
            if not identificador:
                flash("Informe o número do atendimento.")
            else:
                try:
                    with TravaExecucao(diretorio_logs):
                        orquestrador = Orquestrador(
                            diretorio_credenciais,
                            diretorio_logs,
                        )
                        orquestrador.integrar_paciente(identificador)
                        resultado = orquestrador.linhas_relatorio
                    if resultado:
                        flash("Integração de um paciente concluída.")
                    else:
                        flash("A integração não gravou este atendimento. Veja o detalhe abaixo.")
                except Exception as erro:
                    logging.error("Falha ao integrar um paciente pelo portal: %s", erro)
                    flash(str(erro))
        return render_template("integrar.html", resultado=resultado, rotulos=ROTULOS)

    def _formulario_medico(atual):
        if request.method == "POST":
            _exigir_csrf()
            try:
                repositorio().salvar_medico(
                    {
                        "cd_medico": request.form.get("cd_medico"),
                        "nm_medico": request.form.get("nm_medico"),
                        "usuario_ids": request.form.get("usuario_ids"),
                        "senha_ids": request.form.get("senha_ids"),
                        "nr_ordem": request.form.get("nr_ordem") or 0,
                        "ie_ativo": request.form.get("ie_ativo") == "1",
                    }
                )
                flash("Médico gravado.")
                return redirect(url_for("medicos"))
            except Exception as erro:
                flash(str(erro))
        return render_template(
            "medico_form.html",
            medico=atual,
            csrf=session.get("csrf"),
        )

    @aplicativo.context_processor
    def contexto():
        if session.get("portal") and not session.get("csrf"):
            session["csrf"] = secrets.token_hex(16)
        return {
            "csrf": session.get("csrf", ""),
            "pagina": request.endpoint or "",
            "texto_legivel": _texto_legivel,
            "quando": _quando,
            "dia": _dia,
        }

    return aplicativo


def iniciar_portal(diretorio_credenciais, diretorio_logs, host="0.0.0.0", porta=8080):
    CarregadorCredenciais(diretorio_credenciais).obter("portal", ("usuario", "senha"))
    aplicativo = criar_aplicativo(diretorio_credenciais, diretorio_logs)
    logging.info("Portal em http://%s:%s", host, porta)
    aplicativo.run(host=host, port=porta, debug=False, use_reloader=False)


def _filtros_pacientes(args):
    return {
        "busca": (args.get("busca") or "").strip(),
        "status": (args.get("status") or "").strip(),
        "medico": (args.get("medico") or "").strip(),
        "data_de": _data(args.get("data_de")),
        "data_ate": _data(args.get("data_ate")),
        "integrado_de": _inicio_dia(args.get("integrado_de")),
        "integrado_ate": _fim_dia(args.get("integrado_ate")),
        "data_de_texto": (args.get("data_de") or "").strip(),
        "data_ate_texto": (args.get("data_ate") or "").strip(),
        "integrado_de_texto": (args.get("integrado_de") or "").strip(),
        "integrado_ate_texto": (args.get("integrado_ate") or "").strip(),
    }


def _filtros_logs(args):
    return {
        "comando": (args.get("comando") or "").strip(),
        "status": (args.get("status") or "").strip(),
        "data_de": _inicio_dia(args.get("data_de")),
        "data_ate": _fim_dia(args.get("data_ate")),
        "data_de_texto": (args.get("data_de") or "").strip(),
        "data_ate_texto": (args.get("data_ate") or "").strip(),
    }


def _medicos_filtro(fila):
    vistos = {}
    for medico in fila.listar_medicos_portal() + fila.listar_medicos_da_fila():
        codigo = medico.get("cd_medico") or ""
        if codigo and codigo not in vistos:
            vistos[codigo] = medico.get("nm_medico") or codigo
    return [
        {"cd_medico": codigo, "nm_medico": nome}
        for codigo, nome in sorted(vistos.items(), key=lambda item: item[1].casefold())
    ]


def _data(texto):
    texto = (texto or "").strip()
    if not texto:
        return None
    try:
        return datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        return None


def _inicio_dia(texto):
    data = _data(texto)
    if not data:
        return None
    return datetime(data.year, data.month, data.day)


def _fim_dia(texto):
    inicio = _inicio_dia(texto)
    if not inicio:
        return None
    return inicio + timedelta(days=1)


def _texto_legivel(valor):
    import re

    texto = "" if valor is None else str(valor)
    texto = re.sub(r"(?i)<br\s*/?>", "\n", texto)
    texto = re.sub(r"(?i)</p>", "\n", texto)
    texto = re.sub(r"<[^>]+>", " ", texto)
    texto = texto.replace("&nbsp;", " ").replace("&#x2003;", " ")
    linhas = [" ".join(linha.split()) for linha in texto.splitlines()]
    return "\n".join(linha for linha in linhas if linha).strip()


def _quando(valor):
    if not valor:
        return "—"
    if hasattr(valor, "strftime"):
        if hasattr(valor, "hour"):
            return valor.strftime("%d/%m/%Y %H:%M")
        return valor.strftime("%d/%m/%Y")
    return str(valor)


def _dia(valor):
    if not valor:
        return "—"
    if hasattr(valor, "strftime"):
        return valor.strftime("%d/%m/%Y")
    return str(valor)


def _exigir_csrf():
    if request.form.get("csrf") != session.get("csrf"):
        raise ValueError("A sessão do portal expirou. Entre de novo e repita a ação.")


def _segredo(diretorio_logs):
    caminho = os.path.join(diretorio_logs, ".portal_segredo")
    os.makedirs(diretorio_logs, exist_ok=True)
    if os.path.isfile(caminho):
        with open(caminho, encoding="utf-8") as arquivo:
            valor = arquivo.read().strip()
            if valor:
                return valor
    valor = secrets.token_hex(32)
    with open(caminho, "w", encoding="utf-8") as arquivo:
        arquivo.write(valor)
    return valor
