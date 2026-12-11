import io
import os
import tempfile
import unittest

import app as aurora_app
from db_engine import seed_demo_data


class AuroraPetEcossistemaTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_aurora.db")
        os.environ["AURORA_DB_PATH"] = self.db_path
        seed_demo_data(self.db_path, force=True)
        aurora_app.app.config["TESTING"] = True
        self.client = aurora_app.app.test_client()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_01_home_health_and_resumo(self):
        resp_home = self.client.get("/")
        self.assertEqual(resp_home.status_code, 200)
        self.assertIn("AuroraPet", resp_home.get_data(as_text=True))

        resp_health = self.client.get("/health")
        self.assertEqual(resp_health.status_code, 200)
        self.assertEqual(resp_health.get_json()["status"], "ok")

        resumo = self.client.get("/api/resumo").get_json()
        self.assertGreaterEqual(resumo["total_pets"], 15)
        self.assertEqual(resumo["total_ongs"], 4)

    def test_02_rua_sinalizacao_cria_perfil_e_recomenda_ong_com_vaga(self):
        # Coordenada próxima ao Janga/Paulista (ONG 4 está lotada 25/25, então deve recomendar a mais próxima COM vaga: ONG 2 Olinda)
        payload = {
            "nome_pet": "Paçoca da Praia",
            "especie": "Cão",
            "porte": "Médio",
            "condicao_aparente": "Desnutrido / Com fome e sede",
            "bairro": "Janga",
            "cidade": "Paulista - PE",
            "endereco_referencia": "Orla do Janga, próximo à praça",
            "latitude": -7.9360,
            "longitude": -34.8260,
            "reportado_por": "Morador Teste",
            "solicitar_resgate": True,
        }
        resp = self.client.post("/api/rua/sinalizacoes", json=payload)
        self.assertEqual(resp.status_code, 201)
        body = resp.get_json()
        self.assertIn("RUA-2026-", body["registro_pet"])
        self.assertGreater(body["ong_mais_proxima"]["vagas_disponiveis"], 0)
        self.assertNotEqual(body["ong_mais_proxima"]["id_ong"], 4)

        # Exportação CSV do relatório territorial
        csv_resp = self.client.get("/relatorio/mapeamento-rua.csv")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("Paçoca da Praia", csv_resp.get_data(as_text=True))

    def test_03_ong_acolhe_resgate_e_bloqueia_quando_lotada(self):
        # ONG 4 está lotada (25/25) -> tentar acolher sinalização 1 na ONG 4 deve retornar 400
        resp_full = self.client.post("/api/rua/sinalizacoes/1/acolher", json={"id_ong": 4})
        self.assertEqual(resp_full.status_code, 400)

        # Acolher na ONG 1 (36/45 -> 37/45) deve funcionar
        resp_ok = self.client.post("/api/rua/sinalizacoes/1/acolher", json={"id_ong": 1})
        self.assertEqual(resp_ok.status_code, 200)

        ongs = self.client.get("/api/ongs").get_json()["ongs"]
        ong1 = next(o for o in ongs if o["id_ong"] == 1)
        self.assertEqual(ong1["vagas_ocupadas"], 37)

    def test_04_match_adocao_presencial_e_confirmacao_ong(self):
        # Agendar visita presencial para o Pet 1 (Caramelo, na ONG 1)
        resp_int = self.client.post(
            "/api/adocoes/interesses",
            json={
                "id_pet": 1,
                "nome_interessado": "Ana Clara Teste",
                "cpf": "12312312399",
                "telefone": "(81) 99888-7766",
                "motivo_busca": "Apoio emocional na rotina",
                "data_visita_sugerida": "2026-06-20",
            },
        )
        self.assertEqual(resp_int.status_code, 201)
        id_interesse = resp_int.get_json()["interesse"]["id_interesse"]

        # ONG confirma adoção presencial + Termo Assinado
        resp_conf = self.client.post(f"/api/adocoes/interesses/{id_interesse}/confirmar")
        self.assertEqual(resp_conf.status_code, 200)

        pet1 = self.client.get("/api/pets/1").get_json()
        self.assertEqual(pet1["status_adocao"], "Adotado")

    def test_05_criar_perfil_pet_vacinas_mural_medico_e_sql_trigger(self):
        # Criar perfil de pet com vacina inicial
        resp_pet = self.client.post(
            "/api/pets",
            json={
                "nome": "Bento",
                "especie": "Gato",
                "origem_cadastro": "TUTOR",
                "vacina_inicial": "Quádrupla Felina V4",
                "proxima_dose": "2027-06-10",
            },
        )
        self.assertEqual(resp_pet.status_code, 201)
        pet_id = resp_pet.get_json()["id_pet"]

        # Adicionar novo registro na carteira digital
        resp_vac = self.client.post(
            f"/api/pets/{pet_id}/vacinas",
            json={"tipo_registro": "Vacina", "nome_item": "Antirrábica", "data_aplicacao": "2026-06-11"},
        )
        self.assertEqual(resp_vac.status_code, 201)
        detalhe = self.client.get(f"/api/pets/{pet_id}").get_json()
        self.assertEqual(len(detalhe["vacinas"]), 2)

        # Upload de foto simulado
        fake_img = (io.BytesIO(b"\x89PNG\r\n\x1a\nfake"), "teste.png")
        up = self.client.post("/api/upload", data={"foto": fake_img}, content_type="multipart/form-data")
        self.assertEqual(up.status_code, 201)

        # Mural postagem + comentário
        post = self.client.post(
            "/api/comunidade/mural",
            json={"autor_nome": "ONG AuroraPet", "autor_tipo": "ONG", "legenda": "Bento vacinado!"},
        )
        self.assertEqual(post.status_code, 201)
        pid = post.get_json()["id_postagem"]
        com = self.client.post(
            f"/api/comunidade/mural/{pid}/comentarios",
            json={"autor_nome": "João", "texto": "Parabéns pelo cuidado!"},
        )
        self.assertEqual(com.status_code, 201)

        # Parecer médico
        med = self.client.post(
            "/api/saude-emocional",
            json={
                "nome_profissional": "Dr. Renato Silva",
                "especialidade": "Psiquiatria",
                "registro_conselho": "CRM-PE 19999",
                "depoimento": "O convívio com animais auxilia na rotina afetiva junto ao tratamento médico.",
            },
        )
        self.assertEqual(med.status_code, 201)

        # Doação disparando Trigger SQL + verificação das 17 consultas analíticas
        doacao = self.client.post(
            "/api/doacoes",
            json={"nome_doador": "Lucas", "cpf_cnpj": "11111111111", "valor": 100.0, "id_campanha": 2},
        )
        self.assertEqual(doacao.status_code, 201)
        # Doador 1 tinha 550.00 (350 + 200) -> passa a 650.00 pelo trigger
        self.assertAlmostEqual(doacao.get_json()["doador"]["historico_total_doado"], 650.0)

        sql_res = self.client.get("/api/impacto-sql").get_json()
        self.assertEqual(len(sql_res["consultas"]), 17)


if __name__ == "__main__":
    unittest.main()
