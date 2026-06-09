CREATE DATABASE IF NOT EXISTS ong_aurorapet;
USE ong_aurorapet;

CREATE TABLE Doador (
    id_doador INT AUTO_INCREMENT PRIMARY KEY,
    nome_completo_ou_razao VARCHAR(150) NOT NULL,
    cpf_cnpj VARCHAR(14) UNIQUE NOT NULL,
    email VARCHAR(100),
    historico_total_doado DECIMAL(12,2) DEFAULT 0.00
);

CREATE TABLE Voluntario (
    id_voluntario INT AUTO_INCREMENT PRIMARY KEY,
    nome_completo VARCHAR(150) NOT NULL,
    especialidade VARCHAR(100) NOT NULL,
    horas_acumuladas INT DEFAULT 0 CHECK (horas_acumuladas >= 0)
);

CREATE TABLE Adotante (
    id_adotante INT AUTO_INCREMENT PRIMARY KEY,
    nome_completo VARCHAR(150) NOT NULL,
    cpf VARCHAR(11) UNIQUE NOT NULL,
    telefone VARCHAR(15),
    endereco VARCHAR(255),
    termo_responsabilidade_assinado TINYINT(1) DEFAULT 0
);

CREATE TABLE Campanha (
    id_campanha INT AUTO_INCREMENT PRIMARY KEY,
    titulo VARCHAR(150) NOT NULL,
    meta_financeira DECIMAL(12,2) NOT NULL CHECK (meta_financeira > 0),
    status_campanha VARCHAR(50) NOT NULL
);

CREATE TABLE Pet (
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

CREATE TABLE Doacao (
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

CREATE TABLE Cuidado_Pet (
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

DELIMITER $$
CREATE TRIGGER trg_atualiza_historico_doador
AFTER INSERT ON Doacao
FOR EACH ROW
BEGIN
    UPDATE Doador
       SET historico_total_doado = historico_total_doado + NEW.valor
     WHERE id_doador = NEW.id_doador;
END$$
DELIMITER ;

CREATE VIEW vw_dashboard_campanhas AS
SELECT
    c.id_campanha,
    c.titulo,
    c.meta_financeira,
    c.status_campanha,
    COALESCE(SUM(d.valor), 0.00) AS total_arrecadado,
    (c.meta_financeira - COALESCE(SUM(d.valor), 0.00)) AS saldo_restante
FROM Campanha c
LEFT JOIN Doacao d ON d.id_campanha = c.id_campanha
GROUP BY c.id_campanha, c.titulo, c.meta_financeira, c.status_campanha;

CREATE VIEW vw_dashboard_impacto AS
SELECT
    p.especie,
    p.status_adocao,
    COUNT(*) AS total_pets
FROM Pet p
GROUP BY p.especie, p.status_adocao;

INSERT INTO Doador (id_doador, nome_completo_ou_razao, cpf_cnpj, email, historico_total_doado) VALUES
(1, 'João Victor Viana Oliveira Silva', '11111111111', 'joao.victor@email.com', 0.00),
(2, 'Clara Maria Cavalcanti', '22222222222', 'clara@email.com', 0.00),
(3, 'Empresa Alimentos Recife S.A.', '12345678000100', 'corporativo@recifealimentos.com', 0.00),
(4, 'Instituto Amigos dos Animais', '22334455000122', 'contato@amigos.org', 0.00),
(5, 'Carlos Eduardo Lins', '55555555555', 'carlos.lins@email.com', 0.00),
(6, 'Mariana Souza Santos', '66666666666', 'mariana@email.com', 0.00),
(7, 'Farmácia Vida Animal Ltda.', '33445566000133', 'parcerias@vidaanimal.com', 0.00),
(8, 'Juliana Mendes Cruz', '77777777777', 'juliana.cruz@email.com', 0.00);

INSERT INTO Voluntario (id_voluntario, nome_completo, especialidade, horas_acumuladas) VALUES
(1, 'Brener Santana Magalhães', 'Resgate de Campo', 45),
(2, 'João Kleber Queiroz da Silva', 'Auxílio Operacional', 30),
(3, 'Aughusto José Brito da Silva', 'Apoio Veterinário', 60),
(4, 'Leonardo Coelho Nunes', 'Feiras de Adoção', 18),
(5, 'Pedro Henrique Reis Alcantara da Silva', 'Logística', 22),
(6, 'Amanda Viana Oliveira', 'Triagem Clínica', 36),
(7, 'Rafaela Moura Santos', 'Banho e Higiene', 14),
(8, 'Carlos Augusto Menezes', 'Atendimento ao Público', 27);

INSERT INTO Adotante (id_adotante, nome_completo, cpf, telefone, endereco, termo_responsabilidade_assinado) VALUES
(1, 'Leonardo Coelho Nunes', '33333333333', '(81) 98888-2222', 'Recife - PE', 1),
(2, 'Pedro Henrique Reis Alcantara da Silva', '44444444444', '(81) 98888-3333', 'Jaboatão dos Guararapes - PE', 1),
(3, 'Mariana Souza Santos', '88888888888', '(81) 99111-8888', 'Olinda - PE', 1),
(4, 'Carlos Eduardo Lins', '99999999999', '(81) 99222-9999', 'Recife - PE', 1),
(5, 'Juliana Mendes Cruz', '12121212121', '(81) 99333-4444', 'Paulista - PE', 1),
(6, 'Rafaela Moura Santos', '34343434343', '(81) 99444-5555', 'Recife - PE', 1),
(7, 'Amanda Viana Oliveira', '56565656565', '(81) 99555-6666', 'Camaragibe - PE', 1),
(8, 'Carlos Augusto Menezes', '78787878787', '(81) 99666-7777', 'Recife - PE', 1);

INSERT INTO Campanha (id_campanha, titulo, meta_financeira, status_campanha) VALUES
(1, 'Mutirão do Resgate - Caso Canil Clandestino', 8000.00, 'Ativa'),
(2, 'Inverno Aquecido para Patinhas', 3000.00, 'Planejada'),
(3, 'Campanha de Castração Zona Norte', 15000.00, 'Concluída'),
(4, 'Ração para o Abrigo Central', 5000.00, 'Ativa'),
(5, 'Vacinação Solidária', 7000.00, 'Ativa'),
(6, 'Lar Temporário para Filhotes', 4500.00, 'Planejada');

INSERT INTO Pet (id_pet, nome, especie, data_resgate, status_saude, status_adocao, id_adotante) VALUES
(1, 'Caramelo', 'Cão', '2026-01-15', 'Saudável e vacinado', 'Disponível', NULL),
(2, 'Bolinha', 'Cão', '2026-02-10', 'Tratamento de Erliquiose', 'Em Tratamento', NULL),
(3, 'Frajola', 'Gato', '2026-03-01', 'Saudável', 'Adotado', 1),
(4, 'Luna', 'Gato', '2026-03-12', 'Recuperação cirúrgica', 'Em Tratamento', NULL),
(5, 'Rex', 'Cão', '2026-04-05', 'Saudável', 'Adotado', 2),
(6, 'Pipoca', 'Cão', '2026-04-22', 'Saudável', 'Disponível', NULL),
(7, 'Mimi', 'Gato', '2026-05-03', 'Desnutrição leve', 'Disponível', NULL),
(8, 'Tigrinho', 'Gato', '2026-05-11', 'Saudável', 'Adotado', 3),
(9, 'Nina', 'Cão', '2026-05-18', 'Recuperação pós-resgate', 'Em Tratamento', NULL),
(10, 'Thor', 'Cão', '2026-05-25', 'Saudável', 'Disponível', NULL),
(11, 'Mel', 'Gato', '2026-06-02', 'Saudável', 'Adotado', 4),
(12, 'Bidu', 'Cão', '2026-06-08', 'Triagem inicial', 'Disponível', NULL);

INSERT INTO Cuidado_Pet (id_voluntario, id_pet, data_atendimento, descricao_atividade) VALUES
(1, 1, '2026-01-16', 'Resgate e transporte inicial'),
(3, 2, '2026-02-11', 'Acompanhamento clínico'),
(2, 3, '2026-03-02', 'Organização de adoção responsável'),
(4, 4, '2026-03-15', 'Feira de adoção e divulgação'),
(6, 7, '2026-05-05', 'Triagem clínica inicial'),
(7, 6, '2026-05-08', 'Banho e higiene'),
(8, 10, '2026-05-26', 'Atendimento ao adotante interessado');

INSERT INTO Doacao (id_doacao, valor, data_doacao, forma_pagamento, id_doador, id_campanha) VALUES
(1, 350.00, '2026-01-20', 'Pix', 1, 1),
(2, 1500.00, '2026-03-10', 'Transferência', 2, 3),
(3, 200.00, '2026-04-15', 'Pix', 1, NULL),
(4, 5000.00, '2026-05-05', 'Transferência', 3, 1),
(5, 850.00, '2026-05-12', 'Pix', 5, 4),
(6, 1200.00, '2026-05-20', 'Cartão', 6, 5),
(7, 3000.00, '2026-06-01', 'Transferência', 4, 5),
(8, 450.00, '2026-06-10', 'Pix', 8, 6);