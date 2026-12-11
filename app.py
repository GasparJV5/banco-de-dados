import csv
import html
import io
import os
import secrets
import uuid
from datetime import date
from urllib.parse import quote_plus

from flask import Flask, Response, jsonify, render_template, request, send_from_directory

from db_engine import get_db, haversine_km, init_db, seed_demo_data

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)


def ensure_ready():
    init_db()
    seed_demo_data(force=False)


@app.errorhandler(ValueError)
def handle_value_error(exc):
    return jsonify({"erro": str(exc)}), 400


def row_to_dict(row):
    return dict(row) if row is not None else None


def build_maps_route_url(lat, lng, endereco=""):
    if lat is not None and lng is not None:
        return f"https://www.google.com/maps/dir/?api=1&destination={lat},{lng}"
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(endereco)}"


def enrich_ong(row_dict, ref_lat=None, ref_lng=None):
    cap = max(int(row_dict.get("capacidade_maxima") or 1), 1)
    occ = max(int(row_dict.get("vagas_ocupadas") or 0), 0)
    livres = max(cap - occ, 0)
    pct = round((occ / cap) * 100.0, 1)
    row_dict["vagas_disponiveis"] = livres
    row_dict["taxa_ocupacao_pct"] = pct
    row_dict["rota_url"] = build_maps_route_url(
        row_dict.get("latitude"), row_dict.get("longitude"), row_dict.get("endereco", "")
    )
    if ref_lat is not None and ref_lng is not None:
        row_dict["distancia_km"] = haversine_km(
            ref_lat, ref_lng, row_dict["latitude"], row_dict["longitude"]
        )
    return row_dict


def find_best_ong(conn, lat, lng):
    ongs = [
        enrich_ong(dict(r), lat, lng)
        for r in conn.execute("SELECT * FROM Ong ORDER BY id_ong").fetchall()
    ]
    if not ongs:
        return None, []
    ongs_sorted = sorted(ongs, key=lambda o: o.get("distancia_km", 999999))
    com_vaga = [o for o in ongs_sorted if o["vagas_disponiveis"] > 0]
    chosen = com_vaga[0] if com_vaga else ongs_sorted[0]
    return chosen, ongs_sorted


@app.route("/")
def index():
    ensure_ready()
    return render_template("index.html")


@app.route("/health")
def health():
    ensure_ready()
    return jsonify({"status": "ok", "service": "aurorapet-ecossistema", "version": "2.0.0"})


@app.route("/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(UPLOAD_DIR, filename)


@app.route("/api/upload", methods=["POST"])
def upload_photo():
    if "foto" not in request.files:
        raise ValueError("Nenhum arquivo de imagem enviado no campo 'foto'.")
    file = request.files["foto"]
    if not file or not file.filename:
        raise ValueError("Selecione ou fotografe uma imagem válida.")
    ext = os.path.splitext(file.filename.lower())[1]
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Formato de imagem não suportado. Use JPG, PNG, WEBP ou GIF.")
    safe_name = f"pet_{uuid.uuid4().hex[:14]}{ext}"
    file.save(os.path.join(UPLOAD_DIR, safe_name))
    return jsonify({"url": f"/uploads/{safe_name}", "filename": safe_name}), 201


@app.route("/api/ilustracao-pet/<int:id_pet>.svg")
def pet_svg_portrait(id_pet):
    ensure_ready()
    with get_db() as conn:
        pet = conn.execute(
            "SELECT nome, especie, status_adocao, perfil_emocional FROM Pet WHERE id_pet = ?",
            (id_pet,),
        ).fetchone()

    nome = html.escape(pet["nome"] if pet else f"Pet #{id_pet}")
    especie = (pet["especie"] if pet else "Cão").lower()
    status = html.escape(pet["status_adocao"] if pet else "AuroraPet")
    is_cat = "gat" in especie

    palettes = [
        ("#FFF3E0", "#D9822B", "#8C4A08", "#FFE0B2"),
        ("#E8F5E9", "#5C6BC0", "#283593", "#C5CAE9"),
        ("#F3E5F5", "#424242", "#1B1B1B", "#EEEEEE"),
        ("#E0F7FA", "#78909C", "#37474F", "#CFD8DC"),
        ("#FFF8E1", "#B87333", "#5D3A1A", "#F5CBA7"),
        ("#FCE4EC", "#F5F5F5", "#BDBDBD", "#FFFFFF"),
        ("#EDE7F6", "#D48B45", "#4E342E", "#FFE0B2"),
    ]
    bg, fur, dark, muzzle = palettes[(id_pet - 1) % len(palettes)]

    if is_cat:
        ears_svg = f"""
        <polygon points="135,140 160,72 205,122" fill="{fur}" stroke="{dark}" stroke-width="4" stroke-linejoin="round"/>
        <polygon points="365,140 340,72 295,122" fill="{fur}" stroke="{dark}" stroke-width="4" stroke-linejoin="round"/>
        <polygon points="150,130 165,88 192,120" fill="#F8BBD0"/>
        <polygon points="350,130 335,88 308,120" fill="#F8BBD0"/>
        """
        whiskers_svg = f"""
        <line x1="125" y1="205" x2="185" y2="212" stroke="{dark}" stroke-width="3" stroke-linecap="round"/>
        <line x1="122" y1="222" x2="185" y2="222" stroke="{dark}" stroke-width="3" stroke-linecap="round"/>
        <line x1="375" y1="205" x2="315" y2="212" stroke="{dark}" stroke-width="3" stroke-linecap="round"/>
        <line x1="378" y1="222" x2="315" y2="222" stroke="{dark}" stroke-width="3" stroke-linecap="round"/>
        """
    else:
        ears_svg = f"""
        <ellipse cx="145" cy="175" rx="34" ry="62" transform="rotate(16 145 175)" fill="{dark}"/>
        <ellipse cx="355" cy="175" rx="34" ry="62" transform="rotate(-16 355 175)" fill="{dark}"/>
        """
        whiskers_svg = f"""
        <path d="M 236 236 Q 250 256 264 236" fill="#F06292"/>
        """

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 380" width="500" height="380">
      <defs>
        <linearGradient id="g{id_pet}" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="{bg}"/>
          <stop offset="100%" stop-color="#FFFFFF"/>
        </linearGradient>
      </defs>
      <rect width="500" height="380" fill="url(#g{id_pet})"/>
      <circle cx="250" cy="195" r="138" fill="#FFFFFF" opacity="0.72"/>
      {ears_svg}
      <ellipse cx="250" cy="192" rx="102" ry="88" fill="{fur}" stroke="{dark}" stroke-width="4"/>
      <ellipse cx="250" cy="218" rx="52" ry="38" fill="{muzzle}"/>
      <circle cx="210" cy="175" r="11" fill="#1F2937"/>
      <circle cx="290" cy="175" r="11" fill="#1F2937"/>
      <circle cx="206" cy="171" r="3.8" fill="#FFFFFF"/>
      <circle cx="286" cy="171" r="3.8" fill="#FFFFFF"/>
      <ellipse cx="250" cy="204" rx="14" ry="10" fill="#263238"/>
      <path d="M 250 214 L 250 227 M 232 228 Q 250 242 268 228" stroke="#263238" stroke-width="4" fill="none" stroke-linecap="round"/>
      {whiskers_svg}
      <rect x="192" y="274" width="116" height="18" rx="9" fill="#0D9488"/>
      <circle cx="250" cy="296" r="11" fill="#F59E0B" stroke="#FFFFFF" stroke-width="2"/>
      <rect x="22" y="20" width="165" height="32" rx="16" fill="#0F766E" opacity="0.9"/>
      <text x="104" y="41" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="700" fill="#FFFFFF">{status}</text>
      <text x="250" y="346" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="24" font-weight="800" fill="#1E293B">{nome}</text>
    </svg>"""
    return Response(svg, mimetype="image/svg+xml")


@app.route("/api/resumo")
def api_resumo():
    ensure_ready()
    with get_db() as conn:
        total_pets = conn.execute("SELECT COUNT(*) AS c FROM Pet").fetchone()["c"]
        disponiveis = conn.execute(
            "SELECT COUNT(*) AS c FROM Pet WHERE status_adocao = 'Disponível'"
        ).fetchone()["c"]
        adotados = conn.execute(
            "SELECT COUNT(*) AS c FROM Pet WHERE status_adocao = 'Adotado'"
        ).fetchone()["c"]
        rua_abertos = conn.execute(
            "SELECT COUNT(*) AS c FROM Sinalizacao_Rua WHERE status_resgate <> 'Recolhido pela ONG'"
        ).fetchone()["c"]
        rua_total = conn.execute("SELECT COUNT(*) AS c FROM Sinalizacao_Rua").fetchone()["c"]
        ongs_stats = conn.execute(
            """
            SELECT COUNT(*) AS total_ongs,
                   COALESCE(SUM(capacidade_maxima), 0) AS cap_total,
                   COALESCE(SUM(vagas_ocupadas), 0) AS ocup_total
            FROM Ong
            """
        ).fetchone()
        arrecadado = conn.execute(
            "SELECT ROUND(COALESCE(SUM(valor), 0), 2) AS total FROM Doacao"
        ).fetchone()["total"]
        visitas = conn.execute(
            "SELECT COUNT(*) AS c FROM Interesse_Adocao WHERE status_visita = 'Visita Agendada na ONG'"
        ).fetchone()["c"]

    vagas_livres = max(int(ongs_stats["cap_total"]) - int(ongs_stats["ocup_total"]), 0)
    return jsonify(
        {
            "total_pets": total_pets,
            "pets_disponiveis": disponiveis,
            "pets_adotados": adotados,
            "sinalizacoes_rua_total": rua_total,
            "sinalizacoes_aguardando": rua_abertos,
            "total_ongs": ongs_stats["total_ongs"],
            "vagas_livres_rede": vagas_livres,
            "total_arrecadado": arrecadado,
            "visitas_agendadas": visitas,
        }
    )


@app.route("/api/ongs", methods=["GET", "POST"])
def api_ongs():
    ensure_ready()
    if request.method == "GET":
        lat = request.args.get("lat", type=float)
        lng = request.args.get("lng", type=float)
        with get_db() as conn:
            rows = [
                enrich_ong(dict(r), lat, lng)
                for r in conn.execute("SELECT * FROM Ong ORDER BY id_ong").fetchall()
            ]
        if lat is not None and lng is not None:
            rows.sort(key=lambda o: o.get("distancia_km", 999999))
        com_vaga = [o for o in rows if o["vagas_disponiveis"] > 0]
        recomendada = com_vaga[0] if com_vaga else (rows[0] if rows else None)
        return jsonify({"ongs": rows, "ong_recomendada": recomendada})

    data = request.get_json(silent=True) or {}
    nome = (data.get("nome") or "").strip()
    cnpj = (data.get("cnpj") or "").strip()
    bairro = (data.get("bairro") or "").strip()
    endereco = (data.get("endereco") or "").strip()
    telefone = (data.get("telefone") or "").strip()
    chave_pix = (data.get("chave_pix") or "").strip()
    if not (nome and cnpj and bairro and endereco and telefone and chave_pix):
        raise ValueError("Preencha nome, CNPJ, bairro, endereço, telefone e chave PIX da ONG.")

    cap = int(data.get("capacidade_maxima") or 20)
    occ = int(data.get("vagas_ocupadas") or 0)
    if cap <= 0 or occ < 0:
        raise ValueError("Capacidade máxima deve ser positiva e vagas ocupadas não pode ser negativa.")

    lat = float(data.get("latitude") if data.get("latitude") is not None else -8.0578)
    lng = float(data.get("longitude") if data.get("longitude") is not None else -34.8829)

    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO Ong (
                nome, cnpj, bairro, cidade, endereco, latitude, longitude,
                telefone, whatsapp, horario_recepcao, capacidade_maxima, vagas_ocupadas,
                status_recepcao, chave_pix, como_doar, insumos_prioritarios, sobre
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                nome,
                cnpj,
                bairro,
                (data.get("cidade") or "Recife - PE").strip(),
                endereco,
                lat,
                lng,
                telefone,
                (data.get("whatsapp") or "").strip(),
                (data.get("horario_recepcao") or "Seg a Sáb • 09h às 17h").strip(),
                cap,
                occ,
                (data.get("status_recepcao") or "Recepção Aberta").strip(),
                chave_pix,
                (data.get("como_doar") or "PIX institucional e entrega presencial de insumos.").strip(),
                (data.get("insumos_prioritarios") or "Ração, medicamentos e materiais de higiene").strip(),
                (data.get("sobre") or "").strip(),
            ),
        )
        created = conn.execute("SELECT * FROM Ong WHERE id_ong = ?", (cur.lastrowid,)).fetchone()
    return jsonify(enrich_ong(dict(created))), 201


@app.route("/api/ongs/<int:id_ong>", methods=["PUT"])
def api_update_ong(id_ong):
    ensure_ready()
    data = request.get_json(silent=True) or {}
    with get_db() as conn:
        current = conn.execute("SELECT * FROM Ong WHERE id_ong = ?", (id_ong,)).fetchone()
        if not current:
            return jsonify({"erro": "ONG não encontrada."}), 404

        cap = int(data.get("capacidade_maxima", current["capacidade_maxima"]))
        occ = int(data.get("vagas_ocupadas", current["vagas_ocupadas"]))
        if cap <= 0 or occ < 0:
            raise ValueError("Valores inválidos de capacidade ou ocupação.")

        status_rec = (data.get("status_recepcao") or current["status_recepcao"]).strip()
        if "status_recepcao" not in data:
            if occ >= cap:
                status_rec = "Lotação Máxima"
            elif (occ / cap) >= 0.85:
                status_rec = "Capacidade em Atenção"
            else:
                status_rec = "Recepção Aberta"

        conn.execute(
            """
            UPDATE Ong
               SET horario_recepcao = ?,
                   capacidade_maxima = ?,
                   vagas_ocupadas = ?,
                   status_recepcao = ?,
                   telefone = ?,
                   whatsapp = ?,
                   chave_pix = ?,
                   como_doar = ?,
                   insumos_prioritarios = ?,
                   sobre = ?
             WHERE id_ong = ?
            """,
            (
                (data.get("horario_recepcao") or current["horario_recepcao"]).strip(),
                cap,
                occ,
                status_rec,
                (data.get("telefone") or current["telefone"]).strip(),
                (data.get("whatsapp") if data.get("whatsapp") is not None else current["whatsapp"]),
                (data.get("chave_pix") or current["chave_pix"]).strip(),
                (data.get("como_doar") or current["como_doar"]).strip(),
                (data.get("insumos_prioritarios") if data.get("insumos_prioritarios") is not None else current["insumos_prioritarios"]),
                (data.get("sobre") if data.get("sobre") is not None else current["sobre"]),
                id_ong,
            ),
        )
        updated = conn.execute("SELECT * FROM Ong WHERE id_ong = ?", (id_ong,)).fetchone()
    return jsonify(enrich_ong(dict(updated)))


@app.route("/api/pets", methods=["GET", "POST"])
def api_pets():
    ensure_ready()
    if request.method == "GET":
        status = request.args.get("status_adocao", "").strip()
        especie = request.args.get("especie", "").strip()
        emocional = request.args.get("perfil_emocional", "").strip()
        id_ong = request.args.get("id_ong", type=int)
        busca = request.args.get("busca", "").strip()

        clauses = []
        params = []
        if status:
            clauses.append("p.status_adocao = ?")
            params.append(status)
        if especie:
            clauses.append("p.especie = ?")
            params.append(especie)
        if emocional:
            clauses.append("p.perfil_emocional LIKE ?")
            params.append(f"%{emocional}%")
        if id_ong:
            clauses.append("p.id_ong = ?")
            params.append(id_ong)
        if busca:
            clauses.append("(p.nome LIKE ? OR p.microchip_registro LIKE ? OR p.raca LIKE ?)")
            params.extend([f"%{busca}%", f"%{busca}%", f"%{busca}%"])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT p.*,
                   o.nome AS ong_nome,
                   o.bairro AS ong_bairro,
                   o.cidade AS ong_cidade,
                   o.endereco AS ong_endereco,
                   o.telefone AS ong_telefone,
                   o.whatsapp AS ong_whatsapp,
                   o.horario_recepcao AS ong_horario,
                   o.latitude AS ong_lat,
                   o.longitude AS ong_lng,
                   (SELECT COUNT(*) FROM Vacina_Registro_Pet v WHERE v.id_pet = p.id_pet) AS total_vacinas,
                   (SELECT MIN(v.proxima_dose) FROM Vacina_Registro_Pet v
                     WHERE v.id_pet = p.id_pet AND v.proxima_dose IS NOT NULL) AS proxima_vacina
            FROM Pet p
            LEFT JOIN Ong o ON o.id_ong = p.id_ong
            {where_sql}
            ORDER BY p.id_pet DESC
        """
        with get_db() as conn:
            pets = []
            for r in conn.execute(sql, params).fetchall():
                item = dict(r)
                if not item.get("foto_url"):
                    item["foto_url"] = f"/api/ilustracao-pet/{item['id_pet']}.svg"
                item["ong_rota_url"] = build_maps_route_url(
                    item.get("ong_lat"), item.get("ong_lng"), item.get("ong_endereco") or ""
                )
                pets.append(item)
        return jsonify({"pets": pets})

    # Criar perfil do Pet (ONG ou Tutor para acompanhamento vacinal/registro)
    data = request.get_json(silent=True) or {}
    nome = (data.get("nome") or "").strip()
    especie = (data.get("especie") or "Cão").strip()
    if not nome:
        raise ValueError("Informe o nome do pet para criar o perfil.")

    hoje = date.today().isoformat()
    data_resgate = (data.get("data_resgate") or hoje).strip()
    if data_resgate > hoje:
        raise ValueError("A data de resgate/registro não pode ser uma data futura.")

    origem = (data.get("origem_cadastro") or "TUTOR").strip()
    status_adocao = (
        data.get("status_adocao")
        or ("Acompanhamento Tutor" if origem == "TUTOR" else "Disponível")
    ).strip()
    id_ong = data.get("id_ong") or None
    if id_ong is not None:
        id_ong = int(id_ong) if str(id_ong).strip() else None

    with get_db() as conn:
        next_num = conn.execute("SELECT COALESCE(MAX(id_pet), 0) + 1 AS n FROM Pet").fetchone()["n"]
        registro = (data.get("microchip_registro") or f"AUR-2026-{next_num:04d}").strip()
        cur = conn.execute(
            """
            INSERT INTO Pet (
                nome, especie, data_resgate, status_saude, status_adocao, id_ong,
                porte, sexo, idade_estimada, raca, castrado, microchip_registro,
                temperamento, perfil_emocional, historia, foto_url, origem_cadastro
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                nome,
                especie,
                data_resgate,
                (data.get("status_saude") or "Saudável • Em acompanhamento").strip(),
                status_adocao,
                id_ong,
                (data.get("porte") or "Médio").strip(),
                (data.get("sexo") or "Não informado").strip(),
                (data.get("idade_estimada") or "Adulto jovem").strip(),
                (data.get("raca") or "SRD (Sem Raça Definida)").strip(),
                1 if data.get("castrado") else 0,
                registro,
                (data.get("temperamento") or "Dócil e companheiro").strip(),
                (data.get("perfil_emocional") or "Companhia calma (Ansiedade & Rotina)").strip(),
                (data.get("historia") or "Perfil cadastrado no AuroraPet para acompanhamento integral de saúde e vacinação.").strip(),
                (data.get("foto_url") or "").strip() or None,
                origem,
            ),
        )
        pet_id = cur.lastrowid
        if not data.get("foto_url"):
            conn.execute(
                "UPDATE Pet SET foto_url = ? WHERE id_pet = ?",
                (f"/api/ilustracao-pet/{pet_id}.svg", pet_id),
            )

        vacina_inicial = (data.get("vacina_inicial") or "").strip()
        if vacina_inicial:
            conn.execute(
                """
                INSERT INTO Vacina_Registro_Pet (
                    id_pet, tipo_registro, nome_item, lote_ou_clinica, data_aplicacao, proxima_dose, observacoes
                ) VALUES (?, 'Vacina', ?, ?, ?, ?, ?)
                """,
                (
                    pet_id,
                    vacina_inicial,
                    (data.get("clinica_vacina") or "Registro Inicial AuroraPet").strip(),
                    hoje,
                    (data.get("proxima_dose") or "").strip() or None,
                    "Registrado na criação do perfil do pet.",
                ),
            )

        created = conn.execute("SELECT * FROM Pet WHERE id_pet = ?", (pet_id,)).fetchone()
    return jsonify(dict(created)), 201


@app.route("/api/pets/<int:id_pet>")
def api_pet_detalhe(id_pet):
    ensure_ready()
    with get_db() as conn:
        pet = conn.execute(
            """
            SELECT p.*,
                   o.nome AS ong_nome, o.endereco AS ong_endereco, o.bairro AS ong_bairro,
                   o.telefone AS ong_telefone, o.whatsapp AS ong_whatsapp,
                   o.horario_recepcao AS ong_horario, o.como_doar AS ong_como_doar,
                   o.chave_pix AS ong_pix, o.latitude AS ong_lat, o.longitude AS ong_lng,
                   a.nome_completo AS adotante_nome
            FROM Pet p
            LEFT JOIN Ong o ON o.id_ong = p.id_ong
            LEFT JOIN Adotante a ON a.id_adotante = p.id_adotante
            WHERE p.id_pet = ?
            """,
            (id_pet,),
        ).fetchone()
        if not pet:
            return jsonify({"erro": "Pet não encontrado."}), 404

        vacinas = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM Vacina_Registro_Pet WHERE id_pet = ? ORDER BY data_aplicacao DESC, id_vacina DESC",
                (id_pet,),
            ).fetchall()
        ]
        cuidados = [
            dict(r)
            for r in conn.execute(
                """
                SELECT cp.*, v.nome_completo AS voluntario_nome, v.especialidade
                FROM Cuidado_Pet cp
                JOIN Voluntario v ON v.id_voluntario = cp.id_voluntario
                WHERE cp.id_pet = ?
                ORDER BY cp.data_atendimento DESC
                """,
                (id_pet,),
            ).fetchall()
        ]
        postagens = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM Mural_Postagem WHERE id_pet = ? ORDER BY criado_em DESC",
                (id_pet,),
            ).fetchall()
        ]

    item = dict(pet)
    if not item.get("foto_url"):
        item["foto_url"] = f"/api/ilustracao-pet/{id_pet}.svg"
    item["ong_rota_url"] = build_maps_route_url(
        item.get("ong_lat"), item.get("ong_lng"), item.get("ong_endereco") or ""
    )
    item["vacinas"] = vacinas
    item["cuidados"] = cuidados
    item["postagens"] = postagens
    return jsonify(item)


@app.route("/api/pets/<int:id_pet>/vacinas", methods=["POST"])
def api_add_vacina(id_pet):
    ensure_ready()
    data = request.get_json(silent=True) or {}
    nome_item = (data.get("nome_item") or "").strip()
    if not nome_item:
        raise ValueError("Informe o nome da vacina, vermífugo ou atendimento.")
    data_aplicacao = (data.get("data_aplicacao") or date.today().isoformat()).strip()
    proxima_dose = (data.get("proxima_dose") or "").strip() or None

    with get_db() as conn:
        exists = conn.execute("SELECT id_pet FROM Pet WHERE id_pet = ?", (id_pet,)).fetchone()
        if not exists:
            return jsonify({"erro": "Pet não encontrado."}), 404

        cur = conn.execute(
            """
            INSERT INTO Vacina_Registro_Pet (
                id_pet, tipo_registro, nome_item, lote_ou_clinica, data_aplicacao, proxima_dose, observacoes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                id_pet,
                (data.get("tipo_registro") or "Vacina").strip(),
                nome_item,
                (data.get("lote_ou_clinica") or "Registro Carteira Digital").strip(),
                data_aplicacao,
                proxima_dose,
                (data.get("observacoes") or "").strip(),
            ),
        )
        if data.get("atualizar_status_saude"):
            conn.execute(
                "UPDATE Pet SET status_saude = ? WHERE id_pet = ?",
                ((data.get("atualizar_status_saude") or "").strip(), id_pet),
            )
        rec = conn.execute(
            "SELECT * FROM Vacina_Registro_Pet WHERE id_vacina = ?", (cur.lastrowid,)
        ).fetchone()
    return jsonify(dict(rec)), 201


@app.route("/api/rua/sinalizacoes", methods=["GET", "POST"])
def api_rua_sinalizacoes():
    ensure_ready()
    if request.method == "GET":
        with get_db() as conn:
            sinalizacoes = []
            for r in conn.execute(
                """
                SELECT s.*,
                       p.nome AS pet_nome, p.especie AS pet_especie, p.porte AS pet_porte,
                       p.status_adocao AS pet_status_adocao, p.microchip_registro,
                       o.nome AS ong_nome, o.telefone AS ong_telefone, o.endereco AS ong_endereco,
                       o.latitude AS ong_lat, o.longitude AS ong_lng
                FROM Sinalizacao_Rua s
                JOIN Pet p ON p.id_pet = s.id_pet
                LEFT JOIN Ong o ON o.id_ong = s.id_ong_sugerida
                ORDER BY s.id_sinalizacao DESC
                """
            ).fetchall():
                d = dict(r)
                if not d.get("foto_url"):
                    d["foto_url"] = f"/api/ilustracao-pet/{d['id_pet']}.svg"
                d["ong_rota_url"] = build_maps_route_url(
                    d.get("ong_lat"), d.get("ong_lng"), d.get("ong_endereco") or ""
                )
                sinalizacoes.append(d)

            por_bairro = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM vw_mapa_pontos_rua_por_bairro ORDER BY total_sinalizacoes DESC, bairro ASC"
                ).fetchall()
            ]
        return jsonify({"sinalizacoes": sinalizacoes, "relatorio_bairros": por_bairro})

    data = request.get_json(silent=True) or {}
    bairro = (data.get("bairro") or "").strip()
    endereco_ref = (data.get("endereco_referencia") or "").strip()
    condicao = (data.get("condicao_aparente") or "Animal avistado na rua").strip()
    reportado_por = (data.get("reportado_por") or "Morador Solidário").strip()
    if not (bairro and endereco_ref):
        raise ValueError("Informe o bairro e o ponto de referência onde o animal foi fotografado.")

    lat = float(data.get("latitude") if data.get("latitude") is not None else -8.0578)
    lng = float(data.get("longitude") if data.get("longitude") is not None else -34.8829)
    especie = (data.get("especie") or "Cão").strip()
    porte = (data.get("porte") or "Médio").strip()
    apelido = (data.get("nome_pet") or f"Resgate {bairro}").strip()
    solicitar_resgate = 1 if data.get("solicitar_resgate", True) else 0
    hoje = date.today().isoformat()

    with get_db() as conn:
        ong_recomendada, _ = find_best_ong(conn, lat, lng)
        id_ong_alvo = data.get("id_ong_sugerida") or (
            ong_recomendada["id_ong"] if ong_recomendada else None
        )

        next_num = conn.execute("SELECT COALESCE(MAX(id_pet), 0) + 1 AS n FROM Pet").fetchone()["n"]
        registro = f"RUA-2026-{next_num:04d}"

        cur_pet = conn.execute(
            """
            INSERT INTO Pet (
                nome, especie, data_resgate, status_saude, status_adocao, id_ong,
                porte, sexo, idade_estimada, raca, castrado, microchip_registro,
                temperamento, perfil_emocional, historia, foto_url, origem_cadastro
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, 'RUA')
            """,
            (
                apelido,
                especie,
                hoje,
                f"Na rua • {condicao}",
                "Aguardando Resgate" if solicitar_resgate else "Sinalizado na Rua",
                id_ong_alvo,
                porte,
                (data.get("sexo") or "Não informado").strip(),
                (data.get("idade_estimada") or "A avaliar na triagem").strip(),
                "SRD (Avistado na rua)",
                registro,
                (data.get("temperamento") or "Observado em via pública").strip(),
                "Acolhimento afetivo (Solidão & Luto)",
                f"Perfil criado automaticamente a partir de registro fotográfico cidadão em {bairro} ({endereco_ref}).",
                (data.get("foto_url") or "").strip() or None,
            ),
        )
        pet_id = cur_pet.lastrowid
        foto_final = (data.get("foto_url") or "").strip() or f"/api/ilustracao-pet/{pet_id}.svg"
        conn.execute("UPDATE Pet SET foto_url = ? WHERE id_pet = ?", (foto_final, pet_id))

        status_resgate = "Resgate Solicitado" if solicitar_resgate else "Sinalizado no Mapa"
        cur_sin = conn.execute(
            """
            INSERT INTO Sinalizacao_Rua (
                id_pet, id_ong_sugerida, reportado_por, telefone_contato,
                bairro, cidade, endereco_referencia, latitude, longitude,
                condicao_aparente, observacoes, foto_url, solicitar_resgate, status_resgate
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pet_id,
                id_ong_alvo,
                reportado_por,
                (data.get("telefone_contato") or "").strip(),
                bairro,
                (data.get("cidade") or "Recife - PE").strip(),
                endereco_ref,
                lat,
                lng,
                condicao,
                (data.get("observacoes") or "").strip(),
                foto_final,
                solicitar_resgate,
                status_resgate,
            ),
        )
        sinalizacao = conn.execute(
            "SELECT * FROM Sinalizacao_Rua WHERE id_sinalizacao = ?", (cur_sin.lastrowid,)
        ).fetchone()

    return (
        jsonify(
            {
                "mensagem": "Perfil do pet criado e ponto registrado no mapa comunitário!",
                "sinalizacao": dict(sinalizacao),
                "id_pet": pet_id,
                "registro_pet": registro,
                "ong_mais_proxima": ong_recomendada,
            }
        ),
        201,
    )


@app.route("/api/rua/sinalizacoes/<int:id_sinalizacao>/acolher", methods=["POST"])
def api_acolher_resgate(id_sinalizacao):
    ensure_ready()
    data = request.get_json(silent=True) or {}
    with get_db() as conn:
        sin = conn.execute(
            "SELECT * FROM Sinalizacao_Rua WHERE id_sinalizacao = ?", (id_sinalizacao,)
        ).fetchone()
        if not sin:
            return jsonify({"erro": "Sinalização não encontrada."}), 404
        if sin["status_resgate"] == "Recolhido pela ONG":
            raise ValueError("Este animal já foi recolhido por uma ONG.")

        id_ong = int(data.get("id_ong") or sin["id_ong_sugerida"] or 1)
        ong = conn.execute("SELECT * FROM Ong WHERE id_ong = ?", (id_ong,)).fetchone()
        if not ong:
            raise ValueError("ONG selecionada não existe.")
        if ong["vagas_ocupadas"] >= ong["capacidade_maxima"]:
            raise ValueError(
                f"A {ong['nome']} está com lotação máxima ({ong['vagas_ocupadas']}/{ong['capacidade_maxima']}). Direcione para outra ONG com vaga ou amplie a capacidade."
            )

        novo_ocup = ong["vagas_ocupadas"] + 1
        cap = ong["capacidade_maxima"]
        novo_status_ong = (
            "Lotação Máxima"
            if novo_ocup >= cap
            else ("Capacidade em Atenção" if (novo_ocup / cap) >= 0.85 else "Recepção Aberta")
        )
        novo_status_pet = (data.get("status_adocao") or "Disponível").strip()

        conn.execute(
            "UPDATE Sinalizacao_Rua SET status_resgate = 'Recolhido pela ONG', id_ong_sugerida = ? WHERE id_sinalizacao = ?",
            (id_ong, id_sinalizacao),
        )
        conn.execute(
            """
            UPDATE Pet
               SET id_ong = ?,
                   status_adocao = ?,
                   status_saude = ?
             WHERE id_pet = ?
            """,
            (
                id_ong,
                novo_status_pet,
                (data.get("status_saude") or "Acolhido pela ONG • Em triagem e vacinação").strip(),
                sin["id_pet"],
            ),
        )
        conn.execute(
            "UPDATE Ong SET vagas_ocupadas = ?, status_recepcao = ? WHERE id_ong = ?",
            (novo_ocup, novo_status_ong, id_ong),
        )

    return jsonify({"mensagem": "Animal acolhido pela ONG e capacidade atualizada com sucesso!"})


@app.route("/relatorio/mapeamento-rua.csv")
def export_mapeamento_csv():
    ensure_ready()
    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output, delimiter=";")
    writer.writerow(
        [
            "ID Sinalizacao",
            "Registro Pet",
            "Nome Pet",
            "Especie",
            "Porte",
            "Bairro",
            "Cidade",
            "Ponto de Referencia",
            "Latitude",
            "Longitude",
            "Condicao Aparente",
            "Status Resgate",
            "ONG Vinculada",
            "Data Registro",
        ]
    )
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT s.id_sinalizacao, p.microchip_registro, p.nome, p.especie, p.porte,
                   s.bairro, s.cidade, s.endereco_referencia, s.latitude, s.longitude,
                   s.condicao_aparente, s.status_resgate, COALESCE(o.nome, '-') AS ong_nome, s.criado_em
            FROM Sinalizacao_Rua s
            JOIN Pet p ON p.id_pet = s.id_pet
            LEFT JOIN Ong o ON o.id_ong = s.id_ong_sugerida
            ORDER BY s.bairro ASC, s.id_sinalizacao DESC
            """
        ).fetchall()
        for r in rows:
            writer.writerow(list(r))

    return Response(
        output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=relatorio_mapeamento_animais_rua.csv"},
    )


@app.route("/api/adocoes/interesses", methods=["GET", "POST"])
def api_interesses_adocao():
    ensure_ready()
    if request.method == "GET":
        id_ong = request.args.get("id_ong", type=int)
        where = "WHERE i.id_ong = ?" if id_ong else ""
        params = [id_ong] if id_ong else []
        with get_db() as conn:
            rows = [
                dict(r)
                for r in conn.execute(
                    f"""
                    SELECT i.*, p.nome AS pet_nome, p.especie AS pet_especie, p.foto_url AS pet_foto,
                           o.nome AS ong_nome, o.endereco AS ong_endereco, o.horario_recepcao AS ong_horario,
                           o.telefone AS ong_telefone, o.latitude AS ong_lat, o.longitude AS ong_lng
                    FROM Interesse_Adocao i
                    JOIN Pet p ON p.id_pet = i.id_pet
                    LEFT JOIN Ong o ON o.id_ong = i.id_ong
                    {where}
                    ORDER BY i.id_interesse DESC
                    """,
                    params,
                ).fetchall()
            ]
        return jsonify({"interesses": rows})

    data = request.get_json(silent=True) or {}
    id_pet = data.get("id_pet")
    nome = (data.get("nome_interessado") or "").strip()
    telefone = (data.get("telefone") or "").strip()
    if not (id_pet and nome and telefone):
        raise ValueError("Informe seu nome, telefone e o pet escolhido para agendar a visita na ONG.")

    data_visita = (data.get("data_visita_sugerida") or date.today().isoformat()).strip()
    with get_db() as conn:
        pet = conn.execute(
            """
            SELECT p.*, o.nome AS ong_nome, o.endereco AS ong_endereco,
                   o.telefone AS ong_telefone, o.horario_recepcao AS ong_horario,
                   o.latitude AS ong_lat, o.longitude AS ong_lng
            FROM Pet p
            LEFT JOIN Ong o ON o.id_ong = p.id_ong
            WHERE p.id_pet = ?
            """,
            (int(id_pet),),
        ).fetchone()
        if not pet:
            raise ValueError("Pet não encontrado.")

        cur = conn.execute(
            """
            INSERT INTO Interesse_Adocao (
                id_pet, id_ong, nome_interessado, cpf, telefone,
                motivo_busca, acompanhamento_medico_ciente, data_visita_sugerida, observacoes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(id_pet),
                pet["id_ong"],
                nome,
                (data.get("cpf") or "").strip(),
                telefone,
                (data.get("motivo_busca") or "Companhia afetiva e adoção responsável").strip(),
                1 if data.get("acompanhamento_medico_ciente", True) else 0,
                data_visita,
                (data.get("observacoes") or "").strip(),
            ),
        )
        created = dict(
            conn.execute(
                "SELECT * FROM Interesse_Adocao WHERE id_interesse = ?", (cur.lastrowid,)
            ).fetchone()
        )

    return (
        jsonify(
            {
                "mensagem": f"Visita presencial agendada! Vá conhecer {pet['nome']} na {pet['ong_nome'] or 'ONG parceira'}.",
                "interesse": created,
                "ong": {
                    "nome": pet["ong_nome"],
                    "endereco": pet["ong_endereco"],
                    "telefone": pet["ong_telefone"],
                    "horario": pet["ong_horario"],
                    "rota_url": build_maps_route_url(
                        pet["ong_lat"], pet["ong_lng"], pet["ong_endereco"] or ""
                    ),
                },
            }
        ),
        201,
    )


@app.route("/api/adocoes/interesses/<int:id_interesse>/confirmar", methods=["POST"])
def api_confirmar_adocao_presencial(id_interesse):
    ensure_ready()
    with get_db() as conn:
        inter = conn.execute(
            "SELECT * FROM Interesse_Adocao WHERE id_interesse = ?", (id_interesse,)
        ).fetchone()
        if not inter:
            return jsonify({"erro": "Registro de visita não encontrado."}), 404
        if inter["status_visita"] == "Adoção Concluída":
            raise ValueError("Esta adoção presencial já foi concluída.")

        cpf_limpo = "".join(ch for ch in (inter["cpf"] or "") if ch.isdigit())
        if len(cpf_limpo) < 11:
            cpf_limpo = f"900000{id_interesse:05d}"[:11]

        existing_adotante = conn.execute(
            "SELECT id_adotante FROM Adotante WHERE cpf = ?", (cpf_limpo,)
        ).fetchone()
        if existing_adotante:
            id_adotante = existing_adotante["id_adotante"]
            conn.execute(
                "UPDATE Adotante SET termo_responsabilidade_assinado = 1 WHERE id_adotante = ?",
                (id_adotante,),
            )
        else:
            cur_ad = conn.execute(
                """
                INSERT INTO Adotante (
                    nome_completo, cpf, telefone, endereco, termo_responsabilidade_assinado
                ) VALUES (?, ?, ?, 'Visita Presencial ONG - RMR', 1)
                """,
                (inter["nome_interessado"], cpf_limpo, inter["telefone"]),
            )
            id_adotante = cur_ad.lastrowid

        conn.execute(
            "UPDATE Pet SET status_adocao = 'Adotado', id_adotante = ? WHERE id_pet = ?",
            (id_adotante, inter["id_pet"]),
        )
        conn.execute(
            "UPDATE Interesse_Adocao SET status_visita = 'Adoção Concluída' WHERE id_interesse = ?",
            (id_interesse,),
        )
        if inter["id_ong"]:
            ong = conn.execute("SELECT * FROM Ong WHERE id_ong = ?", (inter["id_ong"],)).fetchone()
            if ong and ong["vagas_ocupadas"] > 0:
                novo_occ = ong["vagas_ocupadas"] - 1
                cap = ong["capacidade_maxima"]
                st = "Capacidade em Atenção" if (novo_occ / cap) >= 0.85 else "Recepção Aberta"
                conn.execute(
                    "UPDATE Ong SET vagas_ocupadas = ?, status_recepcao = ? WHERE id_ong = ?",
                    (novo_occ, st, inter["id_ong"]),
                )

    return jsonify(
        {
            "mensagem": "Adoção presencial confirmada com Termo de Responsabilidade assinado e vaga liberada na ONG!"
        }
    )


@app.route("/api/comunidade/mural", methods=["GET", "POST"])
def api_mural():
    ensure_ready()
    if request.method == "GET":
        with get_db() as conn:
            posts = []
            for r in conn.execute(
                """
                SELECT m.*, o.nome AS ong_nome, p.nome AS pet_nome
                FROM Mural_Postagem m
                LEFT JOIN Ong o ON o.id_ong = m.id_ong
                LEFT JOIN Pet p ON p.id_pet = m.id_pet
                ORDER BY m.id_postagem DESC
                """
            ).fetchall():
                d = dict(r)
                d["comentarios"] = [
                    dict(c)
                    for c in conn.execute(
                        "SELECT * FROM Mural_Comentario WHERE id_postagem = ? ORDER BY id_comentario ASC",
                        (d["id_postagem"],),
                    ).fetchall()
                ]
                posts.append(d)
        return jsonify({"postagens": posts})

    data = request.get_json(silent=True) or {}
    autor_nome = (data.get("autor_nome") or "").strip()
    legenda = (data.get("legenda") or "").strip()
    if not (autor_nome and legenda):
        raise ValueError("Informe o autor e a mensagem/relato para publicar no mural.")

    id_ong = int(data["id_ong"]) if data.get("id_ong") else None
    id_pet = int(data["id_pet"]) if data.get("id_pet") else None
    foto_url = (data.get("foto_url") or "").strip() or (
        f"/api/ilustracao-pet/{id_pet}.svg" if id_pet else None
    )

    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO Mural_Postagem (id_ong, id_pet, autor_nome, autor_tipo, legenda, foto_url)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                id_ong,
                id_pet,
                autor_nome,
                (data.get("autor_tipo") or "Comunidade").strip(),
                legenda,
                foto_url,
            ),
        )
        post = dict(
            conn.execute(
                "SELECT * FROM Mural_Postagem WHERE id_postagem = ?", (cur.lastrowid,)
            ).fetchone()
        )
        post["comentarios"] = []
    return jsonify(post), 201


@app.route("/api/comunidade/mural/<int:id_postagem>/curtir", methods=["POST"])
def api_curtir_post(id_postagem):
    ensure_ready()
    with get_db() as conn:
        conn.execute(
            "UPDATE Mural_Postagem SET curtidas = curtidas + 1 WHERE id_postagem = ?",
            (id_postagem,),
        )
        row = conn.execute(
            "SELECT curtidas FROM Mural_Postagem WHERE id_postagem = ?", (id_postagem,)
        ).fetchone()
        if not row:
            return jsonify({"erro": "Postagem não encontrada."}), 404
    return jsonify({"curtidas": row["curtidas"]})


@app.route("/api/comunidade/mural/<int:id_postagem>/comentarios", methods=["POST"])
def api_comentar_post(id_postagem):
    ensure_ready()
    data = request.get_json(silent=True) or {}
    autor = (data.get("autor_nome") or "").strip()
    texto = (data.get("texto") or "").strip()
    if not (autor and texto):
        raise ValueError("Preencha seu nome e o comentário.")

    with get_db() as conn:
        exists = conn.execute(
            "SELECT id_postagem FROM Mural_Postagem WHERE id_postagem = ?", (id_postagem,)
        ).fetchone()
        if not exists:
            return jsonify({"erro": "Postagem não encontrada."}), 404
        cur = conn.execute(
            """
            INSERT INTO Mural_Comentario (id_postagem, autor_nome, autor_tipo, texto)
            VALUES (?, ?, ?, ?)
            """,
            (
                id_postagem,
                autor,
                (data.get("autor_tipo") or "Comunidade").strip(),
                texto,
            ),
        )
        created = conn.execute(
            "SELECT * FROM Mural_Comentario WHERE id_comentario = ?", (cur.lastrowid,)
        ).fetchone()
    return jsonify(dict(created)), 201


@app.route("/api/saude-emocional", methods=["GET", "POST"])
def api_saude_emocional():
    ensure_ready()
    if request.method == "GET":
        with get_db() as conn:
            relatos = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM Relato_Saude_Emocional ORDER BY id_relato DESC"
                ).fetchall()
            ]
        return jsonify({"relatos": relatos})

    data = request.get_json(silent=True) or {}
    nome = (data.get("nome_profissional") or "").strip()
    especialidade = (data.get("especialidade") or "").strip()
    conselho = (data.get("registro_conselho") or "").strip()
    depoimento = (data.get("depoimento") or "").strip()
    if not (nome and especialidade and conselho and depoimento):
        raise ValueError(
            "Informe nome do médico/profissional, especialidade, CRM/CRP e o relato clínico."
        )

    aviso = (
        data.get("aviso_clinico")
        or "A convivência assistida com animais é recurso complementar de qualidade de vida e não substitui consulta, diagnóstico e acompanhamento médico regular."
    ).strip()

    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO Relato_Saude_Emocional (
                nome_profissional, especialidade, registro_conselho,
                titulo, depoimento, aviso_clinico, status_publicacao
            ) VALUES (?, ?, ?, ?, ?, ?, 'Parecer Médico Cadastrado')
            """,
            (
                nome,
                especialidade,
                conselho,
                (
                    data.get("titulo")
                    or "Indicação clínica complementar sobre vínculo afetivo e bem-estar emocional"
                ).strip(),
                depoimento,
                aviso,
            ),
        )
        created = conn.execute(
            "SELECT * FROM Relato_Saude_Emocional WHERE id_relato = ?", (cur.lastrowid,)
        ).fetchone()
    return jsonify(dict(created)), 201


@app.route("/api/campanhas", methods=["GET"])
def api_campanhas():
    ensure_ready()
    with get_db() as conn:
        campanhas = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM vw_dashboard_campanhas ORDER BY id_campanha ASC"
            ).fetchall()
        ]
        doadores = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM Doador ORDER BY historico_total_doado DESC"
            ).fetchall()
        ]
    return jsonify({"campanhas": campanhas, "doadores": doadores})


@app.route("/api/doacoes", methods=["POST"])
def api_registrar_doacao():
    ensure_ready()
    data = request.get_json(silent=True) or {}
    valor = float(data.get("valor") or 0)
    if valor <= 0:
        raise ValueError("Informe um valor de doação maior que zero.")

    nome_doador = (data.get("nome_doador") or "Apoiador Solidário").strip()
    cpf_cnpj = "".join(ch for ch in (data.get("cpf_cnpj") or "") if ch.isdigit())
    if not cpf_cnpj:
        cpf_cnpj = f"800{uuid.uuid4().int % 100000000:08d}"[:11]

    id_campanha = int(data["id_campanha"]) if data.get("id_campanha") else None
    forma = (data.get("forma_pagamento") or "Pix").strip()

    with get_db() as conn:
        doador = conn.execute(
            "SELECT id_doador FROM Doador WHERE cpf_cnpj = ?", (cpf_cnpj,)
        ).fetchone()
        if doador:
            id_doador = doador["id_doador"]
        else:
            cur_d = conn.execute(
                "INSERT INTO Doador (nome_completo_ou_razao, cpf_cnpj, email) VALUES (?, ?, ?)",
                (nome_doador, cpf_cnpj, (data.get("email") or "").strip() or None),
            )
            id_doador = cur_d.lastrowid

        conn.execute(
            """
            INSERT INTO Doacao (valor, data_doacao, forma_pagamento, id_doador, id_campanha)
            VALUES (?, ?, ?, ?, ?)
            """,
            (valor, date.today().isoformat(), forma, id_doador, id_campanha),
        )
        doador_atualizado = conn.execute(
            "SELECT * FROM Doador WHERE id_doador = ?", (id_doador,)
        ).fetchone()
    return (
        jsonify(
            {
                "mensagem": "Doação registrada! Trigger atualizou automaticamente o histórico do doador.",
                "doador": dict(doador_atualizado),
            }
        ),
        201,
    )


@app.route("/api/impacto-sql")
def api_impacto_sql():
    ensure_ready()
    queries = [
        (
            "Q01",
            "1. Quantidade de pets por espécie e status de adoção",
            "SELECT especie, status_adocao, COUNT(*) AS total FROM Pet GROUP BY especie, status_adocao",
        ),
        (
            "Q02",
            "2. Ranking de doadores por histórico total doado (Trigger)",
            "SELECT nome_completo_ou_razao, ROUND(historico_total_doado, 2) AS historico_total_doado FROM Doador ORDER BY historico_total_doado DESC",
        ),
        (
            "Q03",
            "3. Voluntários mais engajados por horas acumuladas",
            "SELECT nome_completo, especialidade, horas_acumuladas FROM Voluntario ORDER BY horas_acumuladas DESC",
        ),
        (
            "Q04",
            "4. Taxa percentual por status de adoção",
            "SELECT status_adocao, COUNT(*) AS quantidade, ROUND((CAST(COUNT(*) AS REAL)/(SELECT COUNT(*) FROM Pet))*100.0, 2) AS percentual FROM Pet GROUP BY status_adocao",
        ),
        (
            "Q05",
            "5. Pets atualmente disponíveis para adoção",
            "SELECT nome, especie, porte, data_resgate, perfil_emocional FROM Pet WHERE status_adocao = 'Disponível'",
        ),
        (
            "Q06",
            "6. Arrecadação financeira por forma de pagamento",
            "SELECT forma_pagamento, ROUND(SUM(valor), 2) AS total_recebido FROM Doacao GROUP BY forma_pagamento",
        ),
        (
            "Q07",
            "7. Campanhas com total arrecadado consolidado",
            "SELECT c.titulo, ROUND(COALESCE(SUM(d.valor), 0), 2) AS total_arrecadado FROM Campanha c LEFT JOIN Doacao d ON c.id_campanha = d.id_campanha GROUP BY c.id_campanha, c.titulo",
        ),
        (
            "Q08",
            "8. Campanhas que atingiram 50% ou mais da meta (View)",
            "SELECT * FROM vw_dashboard_campanhas WHERE (total_arrecadado / meta_financeira) * 100 >= 50",
        ),
        (
            "Q09",
            "9. Pets adotados e respectivos adotantes com termo assinado",
            "SELECT a.nome_completo AS nome_adotante, p.nome AS nome_pet, p.especie FROM Pet p JOIN Adotante a ON p.id_adotante = a.id_adotante WHERE p.status_adocao = 'Adotado'",
        ),
        (
            "Q10",
            "10. Doadores e suas contribuições por campanha",
            "SELECT d.nome_completo_ou_razao, COALESCE(c.titulo, 'Doação Livre / Caixa Geral') AS campanha, doacao.valor FROM Doacao doacao JOIN Doador d ON d.id_doador = doacao.id_doador LEFT JOIN Campanha c ON c.id_campanha = doacao.id_campanha",
        ),
        (
            "Q11",
            "11. Histórico cronológico de cuidados prestados aos pets",
            "SELECT v.nome_completo AS voluntario, p.nome AS pet, cp.data_atendimento, cp.descricao_atividade FROM Cuidado_Pet cp JOIN Voluntario v ON v.id_voluntario = cp.id_voluntario JOIN Pet p ON p.id_pet = cp.id_pet ORDER BY cp.data_atendimento DESC",
        ),
        (
            "Q12",
            "12. Voluntários com especialidade clínica ou veterinária",
            "SELECT nome_completo, especialidade, horas_acumuladas FROM Voluntario WHERE especialidade LIKE '%Veterin%' OR especialidade LIKE '%Clínic%'",
        ),
        (
            "Q13",
            "13. Arrecadação mensal consolidada",
            "SELECT strftime('%Y-%m', data_doacao) AS periodo, ROUND(SUM(valor), 2) AS arrecadado FROM Doacao GROUP BY periodo ORDER BY periodo",
        ),
        (
            "Q14",
            "14. Pets disponíveis aguardando adoção há mais tempo que a média",
            "SELECT nome, especie, data_resgate FROM Pet WHERE status_adocao = 'Disponível' AND julianday(data_resgate) < (SELECT AVG(julianday(data_resgate)) FROM Pet)",
        ),
        (
            "Q15",
            "15. Campanhas sem doações registradas (prioridade de divulgação)",
            "SELECT c.titulo, c.meta_financeira, c.status_campanha FROM Campanha c LEFT JOIN Doacao d ON d.id_campanha = c.id_campanha WHERE d.id_doacao IS NULL",
        ),
        (
            "V2_RUA",
            "16. [v2] Mapeamento de animais de rua por bairro (View Territorial)",
            "SELECT * FROM vw_mapa_pontos_rua_por_bairro ORDER BY total_sinalizacoes DESC",
        ),
        (
            "V2_ONG",
            "17. [v2] Capacidade e taxa de ocupação das ONGs parceiras (View)",
            "SELECT * FROM vw_lotacao_ongs ORDER BY taxa_ocupacao_pct DESC",
        ),
    ]

    resultados = []
    with get_db() as conn:
        for codigo, titulo, sql in queries:
            rows = [dict(r) for r in conn.execute(sql).fetchall()]
            colunas = list(rows[0].keys()) if rows else []
            resultados.append(
                {
                    "codigo": codigo,
                    "titulo": titulo,
                    "sql": sql,
                    "colunas": colunas,
                    "linhas": rows,
                }
            )
    return jsonify({"consultas": resultados})


if __name__ == "__main__":
    ensure_ready()
    port = int(os.environ.get("AURORA_PORT", "5080"))
    app.run(host="127.0.0.1", port=port, debug=False)
