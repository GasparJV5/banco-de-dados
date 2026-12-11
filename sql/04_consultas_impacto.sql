USE ong_aurorapet;

-- ============================================================================
-- PROJETO AURORAPET — PARTE 3: 15 CONSULTAS DE IMPACTO SOCIAL E BEM-ESTAR ANIMAL
-- ============================================================================

-- Consulta 1: Quantidade de pets por espécie e status de adoção
SELECT especie, status_adocao, COUNT(*) AS total
FROM Pet
GROUP BY especie, status_adocao;

-- Consulta 2: Ranking de doadores por histórico total doado (atualizado via Trigger)
SELECT nome_completo_ou_razao, historico_total_doado
FROM Doador
ORDER BY historico_total_doado DESC;

-- Consulta 3: Voluntários mais engajados por horas acumuladas
SELECT nome_completo, especialidade, horas_acumuladas
FROM Voluntario
ORDER BY horas_acumuladas DESC;

-- Consulta 4: Taxa de adoção em relação ao total de pets cadastrados
SELECT
    status_adocao,
    COUNT(*) AS quantidade,
    ROUND((COUNT(*) / (SELECT COUNT(*) FROM Pet)) * 100, 2) AS percentual
FROM Pet
GROUP BY status_adocao;

-- Consulta 5: Pets atualmente disponíveis para adoção
SELECT nome, especie, data_resgate
FROM Pet
WHERE status_adocao = 'Disponível';

-- Consulta 6: Arrecadação financeira por forma de pagamento
SELECT forma_pagamento, SUM(valor) AS total_recebido
FROM Doacao
GROUP BY forma_pagamento;

-- Consulta 7: Campanhas com total arrecadado consolidado
SELECT c.titulo, COALESCE(SUM(d.valor), 0) AS total_arrecadado
FROM Campanha c
LEFT JOIN Doacao d ON c.id_campanha = d.id_campanha
GROUP BY c.id_campanha, c.titulo;

-- Consulta 8: Campanhas que atingiram 50% ou mais da meta financeira
SELECT *
FROM vw_dashboard_campanhas
WHERE (total_arrecadado / meta_financeira) * 100 >= 50;

-- Consulta 9: Pets adotados e respectivos adotantes responsáveis
SELECT a.nome_completo AS nome_adotante, p.nome AS nome_pet, p.especie
FROM Pet p
JOIN Adotante a ON p.id_adotante = a.id_adotante
WHERE p.status_adocao = 'Adotado';

-- Consulta 10: Doadores e suas contribuições (gerais ou vinculadas a campanhas)
SELECT d.nome_completo_ou_razao, COALESCE(c.titulo, 'Doação Livre / Caixa Geral') AS campanha, doacao.valor
FROM Doacao doacao
JOIN Doador d ON d.id_doador = doacao.id_doador
LEFT JOIN Campanha c ON c.id_campanha = doacao.id_campanha;

-- Consulta 11: Histórico cronológico de cuidados prestados aos pets
SELECT v.nome_completo, p.nome, cp.data_atendimento, cp.descricao_atividade
FROM Cuidado_Pet cp
JOIN Voluntario v ON v.id_voluntario = cp.id_voluntario
JOIN Pet p ON p.id_pet = cp.id_pet
ORDER BY cp.data_atendimento DESC;

-- Consulta 12: Voluntários com especialidade clínica ou veterinária
SELECT nome_completo, especialidade
FROM Voluntario
WHERE especialidade LIKE '%Veterin%' OR especialidade LIKE '%Clínic%';

-- Consulta 13: Arrecadação mensal consolidada
SELECT DATE_FORMAT(data_doacao, '%Y-%m') AS periodo, SUM(valor) AS arrecadado
FROM Doacao
GROUP BY periodo
ORDER BY periodo;

-- Consulta 14: Pets disponíveis que aguardam adoção há mais tempo que a média
SELECT nome, especie, data_resgate
FROM Pet
WHERE status_adocao = 'Disponível'
  AND data_resgate < (SELECT AVG(data_resgate) FROM Pet);

-- Consulta 15: Campanhas que ainda não receberam doações (prioridade de divulgação)
SELECT c.titulo
FROM Campanha c
LEFT JOIN Doacao d ON d.id_campanha = c.id_campanha
WHERE d.id_doacao IS NULL;
