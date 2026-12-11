USE ong_aurorapet;

DROP TRIGGER IF EXISTS trg_atualiza_historico_doador;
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

CREATE OR REPLACE VIEW vw_dashboard_campanhas AS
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

CREATE OR REPLACE VIEW vw_dashboard_impacto AS
SELECT
    p.especie,
    p.status_adocao,
    COUNT(*) AS total_pets
FROM Pet p
GROUP BY p.especie, p.status_adocao;
