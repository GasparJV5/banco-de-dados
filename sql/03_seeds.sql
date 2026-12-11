USE ong_aurorapet;

-- Dados fictícios de demonstração (nomes, documentos e contatos meramente ilustrativos).

INSERT INTO Doador (id_doador, nome_completo_ou_razao, cpf_cnpj, email, historico_total_doado) VALUES
(1, 'Lucas Almeida Ferreira', '11111111111', 'lucas.ferreira@exemplo.com', 0.00),
(2, 'Clara Maria Cavalcanti', '22222222222', 'clara.cavalcanti@exemplo.com', 0.00),
(3, 'Empresa Alimentos Recife S.A.', '12345678000100', 'corporativo@recifealimentos.exemplo.com', 0.00),
(4, 'Instituto Amigos dos Animais', '22334455000122', 'contato@amigosanimais.exemplo.org', 0.00),
(5, 'Carlos Eduardo Lins', '55555555555', 'carlos.lins@exemplo.com', 0.00),
(6, 'Mariana Souza Santos', '66666666666', 'mariana.santos@exemplo.com', 0.00),
(7, 'Farmácia Vida Animal Ltda.', '33445566000133', 'parcerias@vidaanimal.exemplo.com', 0.00),
(8, 'Juliana Mendes Cruz', '77777777777', 'juliana.cruz@exemplo.com', 0.00);

INSERT INTO Voluntario (id_voluntario, nome_completo, especialidade, horas_acumuladas) VALUES
(1, 'Bruno Henrique Costa', 'Resgate de Campo', 45),
(2, 'Gabriel Nogueira Lima', 'Auxílio Operacional', 30),
(3, 'Henrique Azevedo Melo', 'Apoio Veterinário', 60),
(4, 'Rafael Teixeira Dias', 'Feiras de Adoção', 18),
(5, 'Matheus Ribeiro Gomes', 'Logística', 22),
(6, 'Amanda Oliveira Rocha', 'Triagem Clínica', 36),
(7, 'Rafaela Moura Santos', 'Banho e Higiene', 14),
(8, 'Carlos Augusto Menezes', 'Atendimento ao Público', 27);

INSERT INTO Adotante (id_adotante, nome_completo, cpf, telefone, endereco, termo_responsabilidade_assinado) VALUES
(1, 'Rafael Teixeira Dias', '33333333333', '(81) 90000-2222', 'Recife - PE', 1),
(2, 'Matheus Ribeiro Gomes', '44444444444', '(81) 90000-3333', 'Jaboatão dos Guararapes - PE', 1),
(3, 'Mariana Souza Santos', '88888888888', '(81) 90000-8888', 'Olinda - PE', 1),
(4, 'Carlos Eduardo Lins', '99999999999', '(81) 90000-9999', 'Recife - PE', 1),
(5, 'Juliana Mendes Cruz', '12121212121', '(81) 90000-4444', 'Paulista - PE', 1),
(6, 'Rafaela Moura Santos', '34343434343', '(81) 90000-5555', 'Recife - PE', 1),
(7, 'Amanda Oliveira Rocha', '56565656565', '(81) 90000-6666', 'Camaragibe - PE', 1),
(8, 'Carlos Augusto Menezes', '78787878787', '(81) 90000-7777', 'Recife - PE', 1);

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
