USE ong_aurorapet;

-- ============================================================================
-- AURORAPET v2.0 — EVOLUÇÃO DO ECOSSISTEMA SOCIAL, GEOLOCALIZADO E AFETIVO
-- Integra resgate cidadão na rua, gestão de capacidade de ONGs, match de adoção
-- presencial, saúde emocional com responsabilidade médica, prontuário vacinal
-- e mural comunitário de fotos e comentários.
-- ============================================================================

-- 1. Diretório e Gestão Operacional de ONGs Parceiras
CREATE TABLE IF NOT EXISTS Ong (
    id_ong INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    cnpj VARCHAR(18) UNIQUE NOT NULL,
    bairro VARCHAR(80) NOT NULL,
    cidade VARCHAR(80) NOT NULL DEFAULT 'Recife - PE',
    endereco VARCHAR(255) NOT NULL,
    latitude DECIMAL(10, 7) NOT NULL,
    longitude DECIMAL(10, 7) NOT NULL,
    telefone VARCHAR(25) NOT NULL,
    whatsapp VARCHAR(25),
    horario_recepcao VARCHAR(120) NOT NULL,
    capacidade_maxima INT NOT NULL CHECK (capacidade_maxima > 0),
    vagas_ocupadas INT NOT NULL DEFAULT 0 CHECK (vagas_ocupadas >= 0),
    status_recepcao VARCHAR(40) NOT NULL DEFAULT 'Recepção Aberta',
    chave_pix VARCHAR(120) NOT NULL,
    como_doar VARCHAR(255) NOT NULL,
    insumos_prioritarios VARCHAR(255),
    sobre TEXT
);

-- 2. Enriquecimento do Perfil do Pet (compatível com a tabela Pet original)
ALTER TABLE Pet
    ADD COLUMN id_ong INT NULL,
    ADD COLUMN porte VARCHAR(30) DEFAULT 'Médio',
    ADD COLUMN sexo VARCHAR(20) DEFAULT 'Não informado',
    ADD COLUMN idade_estimada VARCHAR(40) DEFAULT 'Adulto jovem',
    ADD COLUMN raca VARCHAR(80) DEFAULT 'SRD (Sem Raça Definida)',
    ADD COLUMN castrado TINYINT(1) DEFAULT 0,
    ADD COLUMN microchip_registro VARCHAR(60),
    ADD COLUMN temperamento VARCHAR(120) DEFAULT 'Dócil e sociável',
    ADD COLUMN perfil_emocional VARCHAR(120) DEFAULT 'Companhia afetuosa para o dia a dia',
    ADD COLUMN historia TEXT,
    ADD COLUMN foto_url VARCHAR(500),
    ADD COLUMN origem_cadastro VARCHAR(30) DEFAULT 'ONG',
    ADD CONSTRAINT fk_pet_ong FOREIGN KEY (id_ong) REFERENCES Ong(id_ong) ON DELETE SET NULL;

-- 3. Sinalização Fotográfica de Animais na Rua & Solicitação de Resgate
CREATE TABLE IF NOT EXISTS Sinalizacao_Rua (
    id_sinalizacao INT AUTO_INCREMENT PRIMARY KEY,
    id_pet INT NOT NULL,
    id_ong_sugerida INT NULL,
    reportado_por VARCHAR(120) NOT NULL,
    telefone_contato VARCHAR(25),
    bairro VARCHAR(80) NOT NULL,
    cidade VARCHAR(80) NOT NULL DEFAULT 'Recife - PE',
    endereco_referencia VARCHAR(255) NOT NULL,
    latitude DECIMAL(10, 7) NOT NULL,
    longitude DECIMAL(10, 7) NOT NULL,
    condicao_aparente VARCHAR(100) NOT NULL,
    observacoes TEXT,
    foto_url VARCHAR(500),
    solicitar_resgate TINYINT(1) DEFAULT 1,
    status_resgate VARCHAR(40) NOT NULL DEFAULT 'Resgate Solicitado',
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_pet) REFERENCES Pet(id_pet) ON DELETE CASCADE,
    FOREIGN KEY (id_ong_sugerida) REFERENCES Ong(id_ong) ON DELETE SET NULL
);

-- 4. Carteira Digital de Vacinação, Vermifugação e Acompanhamento Clínico
CREATE TABLE IF NOT EXISTS Vacina_Registro_Pet (
    id_vacina INT AUTO_INCREMENT PRIMARY KEY,
    id_pet INT NOT NULL,
    tipo_registro VARCHAR(40) NOT NULL DEFAULT 'Vacina',
    nome_item VARCHAR(120) NOT NULL,
    lote_ou_clinica VARCHAR(120),
    data_aplicacao DATE NOT NULL,
    proxima_dose DATE NULL,
    observacoes VARCHAR(255),
    FOREIGN KEY (id_pet) REFERENCES Pet(id_pet) ON DELETE CASCADE
);

-- 5. Match de Adoção (Cards estilo Tinder -> Visita Presencial na ONG)
CREATE TABLE IF NOT EXISTS Interesse_Adocao (
    id_interesse INT AUTO_INCREMENT PRIMARY KEY,
    id_pet INT NOT NULL,
    id_ong INT NULL,
    nome_interessado VARCHAR(150) NOT NULL,
    cpf VARCHAR(14),
    telefone VARCHAR(25) NOT NULL,
    motivo_busca VARCHAR(120) NOT NULL,
    acompanhamento_medico_ciente TINYINT(1) DEFAULT 1,
    data_visita_sugerida DATE NOT NULL,
    observacoes VARCHAR(255),
    status_visita VARCHAR(40) NOT NULL DEFAULT 'Visita Agendada na ONG',
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_pet) REFERENCES Pet(id_pet) ON DELETE CASCADE,
    FOREIGN KEY (id_ong) REFERENCES Ong(id_ong) ON DELETE SET NULL
);

-- 6. Mural Social da Comunidade e ONGs (Fotos & Comentários)
CREATE TABLE IF NOT EXISTS Mural_Postagem (
    id_postagem INT AUTO_INCREMENT PRIMARY KEY,
    id_ong INT NULL,
    id_pet INT NULL,
    autor_nome VARCHAR(120) NOT NULL,
    autor_tipo VARCHAR(40) NOT NULL DEFAULT 'Comunidade',
    legenda TEXT NOT NULL,
    foto_url VARCHAR(500),
    curtidas INT NOT NULL DEFAULT 0,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_ong) REFERENCES Ong(id_ong) ON DELETE SET NULL,
    FOREIGN KEY (id_pet) REFERENCES Pet(id_pet) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Mural_Comentario (
    id_comentario INT AUTO_INCREMENT PRIMARY KEY,
    id_postagem INT NOT NULL,
    autor_nome VARCHAR(120) NOT NULL,
    autor_tipo VARCHAR(40) NOT NULL DEFAULT 'Comunidade',
    texto VARCHAR(500) NOT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_postagem) REFERENCES Mural_Postagem(id_postagem) ON DELETE CASCADE
);

-- 7. Espaço de Indicação & Orientação Médica sobre Adoção e Saúde Emocional
CREATE TABLE IF NOT EXISTS Relato_Saude_Emocional (
    id_relato INT AUTO_INCREMENT PRIMARY KEY,
    nome_profissional VARCHAR(150) NOT NULL,
    especialidade VARCHAR(100) NOT NULL,
    registro_conselho VARCHAR(40) NOT NULL,
    titulo VARCHAR(160) NOT NULL,
    depoimento TEXT NOT NULL,
    aviso_clinico TEXT NOT NULL,
    status_publicacao VARCHAR(40) NOT NULL DEFAULT 'Espaço Preparado'
);

CREATE INDEX idx_sinalizacao_bairro_status
    ON Sinalizacao_Rua(bairro, status_resgate);

CREATE INDEX idx_vacina_pet_proxima
    ON Vacina_Registro_Pet(id_pet, proxima_dose);

-- Views Analíticas v2: Mapeamento Territorial e Capacidade das ONGs
CREATE OR REPLACE VIEW vw_mapa_pontos_rua_por_bairro AS
SELECT
    s.bairro,
    s.cidade,
    COUNT(*) AS total_sinalizacoes,
    SUM(CASE WHEN s.status_resgate <> 'Recolhido pela ONG' THEN 1 ELSE 0 END) AS aguardando_resgate,
    SUM(CASE WHEN s.status_resgate = 'Recolhido pela ONG' THEN 1 ELSE 0 END) AS acolhidos_por_ong
FROM Sinalizacao_Rua s
GROUP BY s.bairro, s.cidade;

CREATE OR REPLACE VIEW vw_lotacao_ongs AS
SELECT
    o.id_ong,
    o.nome,
    o.bairro,
    o.capacidade_maxima,
    o.vagas_ocupadas,
    GREATEST(o.capacidade_maxima - o.vagas_ocupadas, 0) AS vagas_disponiveis,
    ROUND((o.vagas_ocupadas / o.capacidade_maxima) * 100, 1) AS taxa_ocupacao_pct,
    o.status_recepcao
FROM Ong o;
