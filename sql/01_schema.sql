CREATE DATABASE IF NOT EXISTS ong_aurorapet
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE ong_aurorapet;

CREATE TABLE IF NOT EXISTS Doador (
    id_doador INT AUTO_INCREMENT PRIMARY KEY,
    nome_completo_ou_razao VARCHAR(150) NOT NULL,
    cpf_cnpj VARCHAR(14) UNIQUE NOT NULL,
    email VARCHAR(100),
    historico_total_doado DECIMAL(12,2) DEFAULT 0.00
);

CREATE TABLE IF NOT EXISTS Voluntario (
    id_voluntario INT AUTO_INCREMENT PRIMARY KEY,
    nome_completo VARCHAR(150) NOT NULL,
    especialidade VARCHAR(100) NOT NULL,
    horas_acumuladas INT DEFAULT 0 CHECK (horas_acumuladas >= 0)
);

CREATE TABLE IF NOT EXISTS Adotante (
    id_adotante INT AUTO_INCREMENT PRIMARY KEY,
    nome_completo VARCHAR(150) NOT NULL,
    cpf VARCHAR(11) UNIQUE NOT NULL,
    telefone VARCHAR(15),
    endereco VARCHAR(255),
    termo_responsabilidade_assinado TINYINT(1) DEFAULT 0
);

CREATE TABLE IF NOT EXISTS Campanha (
    id_campanha INT AUTO_INCREMENT PRIMARY KEY,
    titulo VARCHAR(150) NOT NULL,
    meta_financeira DECIMAL(12,2) NOT NULL CHECK (meta_financeira > 0),
    status_campanha VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS Pet (
    id_pet INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    especie VARCHAR(50) NOT NULL,
    data_resgate DATE NOT NULL,
    status_saude VARCHAR(100) NOT NULL,
    status_adocao VARCHAR(50) NOT NULL,
    id_adotante INT NULL,
    FOREIGN KEY (id_adotante) REFERENCES Adotante(id_adotante)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Doacao (
    id_doacao INT AUTO_INCREMENT PRIMARY KEY,
    valor DECIMAL(12,2) NOT NULL CHECK (valor >= 0),
    data_doacao DATE NOT NULL,
    forma_pagamento VARCHAR(50) NOT NULL,
    id_doador INT NOT NULL,
    id_campanha INT NULL,
    FOREIGN KEY (id_doador) REFERENCES Doador(id_doador)
        ON DELETE RESTRICT,
    FOREIGN KEY (id_campanha) REFERENCES Campanha(id_campanha)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Cuidado_Pet (
    id_voluntario INT NOT NULL,
    id_pet INT NOT NULL,
    data_atendimento DATE NOT NULL,
    descricao_atividade VARCHAR(255) NOT NULL,
    PRIMARY KEY (id_voluntario, id_pet, data_atendimento),
    FOREIGN KEY (id_voluntario) REFERENCES Voluntario(id_voluntario)
        ON DELETE RESTRICT,
    FOREIGN KEY (id_pet) REFERENCES Pet(id_pet)
        ON DELETE RESTRICT
);

CREATE INDEX idx_pet_status_busca
    ON Pet(status_adocao, especie);

CREATE INDEX idx_doacao_cronologia
    ON Doacao(data_doacao);

CREATE INDEX idx_cuidado_pet_data
    ON Cuidado_Pet(data_atendimento);
