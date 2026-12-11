const state = {
  modo: "cidadao", // "cidadao" | "ong"
  ongAtivaId: 1,
  ongs: [],
  todosPets: [],
  deckPets: [],
  deckIndex: 0,
  filtroEspecie: "",
  filtroEmocional: "",
  sinalizacoes: [],
  consultasSql: [],
  fotoRuaUploadedUrl: "",
  fotoNovoPetUploadedUrl: "",
  map: null,
  mapLayerGroup: null,
  clickMarker: null,
};

function esc(val) {
  if (val === null || val === undefined) return "";
  return String(val)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function toast(msg, type = "ok") {
  const box = document.getElementById("toastContainer");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

async function api(url, options = {}) {
  const opts = { ...options };
  if (opts.body && !(opts.body instanceof FormData) && typeof opts.body === "object") {
    opts.headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
    opts.body = JSON.stringify(opts.body);
  }
  const resp = await fetch(url, opts);
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.erro || `Erro HTTP ${resp.status}`);
  }
  return data;
}

async function uploadImagem(file) {
  const fd = new FormData();
  fd.append("foto", file);
  const res = await api("/api/upload", { method: "POST", body: fd });
  return res.url;
}

function switchTab(tabId) {
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabId);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === tabId);
  });
  if (tabId === "tabRua") {
    setTimeout(() => {
      initOrRefreshMap();
      if (state.map) state.map.invalidateSize();
    }, 80);
  }
}

/* =========================================================================
   1. KPIs & MODO CIDADÃO / PERFIL ONG
   ========================================================================= */
async function carregarResumo() {
  const r = await api("/api/resumo");
  document.getElementById("kpiDisponiveis").textContent = r.pets_disponiveis;
  document.getElementById("kpiRuaAbertos").textContent = r.sinalizacoes_aguardando;
  document.getElementById("kpiVagasOngs").textContent = r.vagas_livres_rede;
  document.getElementById("kpiAdotados").textContent = r.pets_adotados;
  document.getElementById("kpiArrecadado").textContent = `R$ ${Number(r.total_arrecadado).toLocaleString("pt-BR", { minimumFractionDigits: 2 })}`;
}

function atualizarModoUI() {
  const isOng = state.modo === "ong";
  document.getElementById("btnModoCidadao").classList.toggle("active", !isOng);
  document.getElementById("btnModoOng").classList.toggle("active", isOng);
  document.getElementById("selectOngAtiva").classList.toggle("hidden", !isOng);
  document.getElementById("ongModeBanner").classList.toggle("hidden", !isOng);

  const ong = state.ongs.find((o) => o.id_ong === Number(state.ongAtivaId));
  if (ong) {
    document.getElementById("ongModeText").textContent =
      `${ong.nome} (${ong.vagas_ocupadas}/${ong.capacidade_maxima} vagas ocupadas • ${ong.status_recepcao})`;
    document.getElementById("muralAutorNome").value = isOng ? ong.nome : "";
    document.getElementById("muralAutorTipo").value = isOng ? "ONG" : "Comunidade";
  }
}

/* =========================================================================
   2. DECK DE CARDS ESTILO TINDER & SAÚDE EMOCIONAL
   ========================================================================= */
async function carregarDeckAdocao() {
  const params = new URLSearchParams({ status_adocao: "Disponível" });
  if (state.filtroEspecie) params.set("especie", state.filtroEspecie);
  if (state.filtroEmocional) params.set("perfil_emocional", state.filtroEmocional);

  const data = await api(`/api/pets?${params.toString()}`);
  state.deckPets = data.pets || [];
  state.deckIndex = 0;
  renderCardAtual();
}

function renderCardAtual() {
  const deck = document.getElementById("tinderDeck");
  const counter = document.getElementById("deckCounter");

  if (!state.deckPets.length) {
    counter.textContent = "Nenhum pet disponível com este filtro.";
    deck.innerHTML = `
      <div class="subcard" style="margin:auto;text-align:center;">
        <h4>Nenhum pet encontrado neste filtro</h4>
        <p class="small-muted mt-sm">Experimente limpar os filtros acima ou cadastrar um novo pet acolhido por ONG.</p>
      </div>`;
    return;
  }

  if (state.deckIndex >= state.deckPets.length) {
    counter.textContent = `Você viu todos os ${state.deckPets.length} pets deste filtro`;
    deck.innerHTML = `
      <div class="subcard" style="margin:auto;text-align:center;">
        <h4>🐾 Fim da pilha de cards!</h4>
        <p class="small-muted mt-sm">Clique em ↺ abaixo para rever os animais disponíveis para adoção presencial.</p>
      </div>`;
    return;
  }

  const pet = state.deckPets[state.deckIndex];
  counter.textContent = `Card ${state.deckIndex + 1} de ${state.deckPets.length} • Deslize ou use os botões`;

  deck.innerHTML = `
    <article class="tinder-card" id="activeTinderCard" data-pet-id="${pet.id_pet}">
      <div class="tinder-stamp stamp-love" id="stampLove">ADOTAR 💚</div>
      <div class="tinder-stamp stamp-skip" id="stampSkip">PRÓXIMO</div>
      <div class="tinder-photo-wrap">
        <img src="${esc(pet.foto_url)}" alt="Foto de ${esc(pet.nome)}" />
        <div class="emotional-tag-badge">💚 ${esc(pet.perfil_emocional || "Companhia afetiva")}</div>
      </div>
      <div class="tinder-body">
        <div class="tinder-title-row">
          <h3>${esc(pet.nome)}</h3>
          <span class="pet-code">${esc(pet.microchip_registro || `ID #${pet.id_pet}`)}</span>
        </div>
        <div class="pet-pills">
          <span class="pill">${esc(pet.especie)} • ${esc(pet.porte || "Médio")}</span>
          <span class="pill">${esc(pet.sexo || "")} • ${esc(pet.idade_estimada || "")}</span>
          <span class="pill">${pet.castrado ? "✂️ Castrado(a)" : "Triagem Castração"}</span>
          <span class="pill pill-health">💉 ${pet.total_vacinas || 0} reg. carteira</span>
        </div>
        <p class="tinder-story">${esc(pet.historia || pet.temperamento || "")}</p>
        <div class="tinder-ong-box">
          <strong>🏥 ${esc(pet.ong_nome || "ONG Parceira AuroraPet")}</strong><br/>
          <span>📍 ${esc(pet.ong_endereco || pet.ong_bairro || "Recife - PE")}</span><br/>
          <span>🕒 ${esc(pet.ong_horario || "Visitas presenciais")}</span>
        </div>
      </div>
    </article>
  `;

  bindSwipeGesture(document.getElementById("activeTinderCard"), pet);
}

function bindSwipeGesture(card, pet) {
  if (!card) return;
  let startX = 0;
  let currentX = 0;
  let dragging = false;
  const stampLove = document.getElementById("stampLove");
  const stampSkip = document.getElementById("stampSkip");

  card.addEventListener("pointerdown", (e) => {
    dragging = true;
    startX = e.clientX;
    currentX = 0;
    card.style.transition = "none";
    card.setPointerCapture(e.pointerId);
  });

  card.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    currentX = e.clientX - startX;
    const rot = currentX * 0.05;
    card.style.transform = `translateX(${currentX}px) rotate(${rot}deg)`;
    if (currentX > 25) {
      stampLove.style.opacity = Math.min(currentX / 110, 1);
      stampSkip.style.opacity = 0;
    } else if (currentX < -25) {
      stampSkip.style.opacity = Math.min(Math.abs(currentX) / 110, 1);
      stampLove.style.opacity = 0;
    } else {
      stampLove.style.opacity = 0;
      stampSkip.style.opacity = 0;
    }
  });

  const finish = () => {
    if (!dragging) return;
    dragging = false;
    card.style.transition = "transform 0.22s ease, opacity 0.22s ease";
    if (currentX > 105) {
      abrirModalAdocao(pet);
      card.style.transform = "translateX(0) rotate(0)";
      stampLove.style.opacity = 0;
    } else if (currentX < -105) {
      card.style.transform = "translateX(-420px) rotate(-18deg)";
      card.style.opacity = "0";
      setTimeout(() => {
        state.deckIndex += 1;
        renderCardAtual();
      }, 180);
    } else {
      card.style.transform = "translateX(0) rotate(0)";
      stampLove.style.opacity = 0;
      stampSkip.style.opacity = 0;
    }
  };

  card.addEventListener("pointerup", finish);
  card.addEventListener("pointercancel", finish);
}

function abrirModalAdocao(pet) {
  if (!pet) return;
  document.getElementById("adocaoIdPet").value = pet.id_pet;
  document.getElementById("modalAdotarTitulo").textContent = `💚 Visitar ${pet.nome} na ONG para Adoção`;
  document.getElementById("adocaoDataVisita").value = new Date().toISOString().slice(0, 10);
  document.getElementById("modalAdotarResumoOng").innerHTML = `
    <strong>🏥 Local da Adoção Presencial: ${esc(pet.ong_nome || "ONG AuroraPet")}</strong><br/>
    📍 ${esc(pet.ong_endereco || "Recife - PE")}<br/>
    📞 ${esc(pet.ong_telefone || "-")} • 🕒 ${esc(pet.ong_horario || "")}<br/>
    <a href="${esc(pet.ong_rota_url)}" target="_blank" rel="noopener" class="btn btn-xs btn-primary mt-sm">🗺️ Abrir Rota até a ONG</a>
  `;
  document.getElementById("modalAdotar").showModal();
}

async function carregarSaudeEmocional() {
  const data = await api("/api/saude-emocional");
  const wrap = document.getElementById("relatosMedicosList");
  wrap.innerHTML = (data.relatos || [])
    .map(
      (r) => `
      <div class="relato-item">
        <div class="relato-meta">${esc(r.nome_profissional)} • ${esc(r.especialidade)} (${esc(r.registro_conselho)})</div>
        <strong>${esc(r.titulo)}</strong>
        <p class="mt-sm">${esc(r.depoimento)}</p>
        <div class="relato-warn">⚠️ ${esc(r.aviso_clinico)}</div>
      </div>`
    )
    .join("");
}

/* =========================================================================
   3. RUA & MAPA COMUNITÁRIO + ONG MAIS PRÓXIMA
   ========================================================================= */
async function atualizarSugestaoOngProxima() {
  const lat = parseFloat(document.getElementById("ruaLat").value);
  const lng = parseFloat(document.getElementById("ruaLng").value);
  if (Number.isNaN(lat) || Number.isNaN(lng)) return;

  const data = await api(`/api/ongs?lat=${lat}&lng=${lng}`);
  const rec = data.ong_recomendada;
  const box = document.getElementById("boxOngMaisProxima");
  if (!rec) {
    box.textContent = "Nenhuma ONG cadastrada no momento.";
    return;
  }
  box.innerHTML = `
    <strong>🏥 ONG mais próxima com recepção recomendada:</strong><br/>
    <strong>${esc(rec.nome)}</strong> — a <strong>${rec.distancia_km} km</strong> deste ponto<br/>
    <span>Vagas livres: <strong>${rec.vagas_disponiveis}</strong> (${rec.vagas_ocupadas}/${rec.capacidade_maxima}) • 📞 ${esc(rec.telefone)}</span>
    <div class="mt-sm">
      <a href="${esc(rec.rota_url)}" target="_blank" rel="noopener" class="btn btn-xs btn-secondary">🗺️ Ver Rota até esta ONG</a>
    </div>
  `;
}

function initOrRefreshMap() {
  if (typeof L === "undefined") {
    document.getElementById("mapaRua").innerHTML =
      `<div class="card-pad"><p class="small-muted">Mapa visual offline — os registros e cálculos geoespaciais de distância continuam funcionando normalmente abaixo.</p></div>`;
    return;
  }
  if (!state.map) {
    state.map = L.map("mapaRua").setView([-8.0578, -34.8829], 12);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap",
    }).addTo(state.map);
    state.mapLayerGroup = L.layerGroup().addTo(state.map);

    state.map.on("click", (ev) => {
      const { lat, lng } = ev.latlng;
      document.getElementById("ruaLat").value = lat.toFixed(6);
      document.getElementById("ruaLng").value = lng.toFixed(6);
      if (state.clickMarker) state.map.removeLayer(state.clickMarker);
      state.clickMarker = L.marker([lat, lng]).addTo(state.map).bindPopup("📍 Novo ponto selecionado").openPopup();
      atualizarSugestaoOngProxima();
    });
  }

  state.mapLayerGroup.clearLayers();

  // Pins das ONGs
  state.ongs.forEach((o) => {
    const circle = L.circleMarker([o.latitude, o.longitude], {
      radius: 10,
      color: "#0f766e",
      fillColor: o.vagas_disponiveis > 0 ? "#0d9488" : "#e11d48",
      fillOpacity: 0.9,
    });
    circle.bindPopup(`
      <strong>🏥 ${esc(o.nome)}</strong><br/>
      Lotação: ${o.vagas_ocupadas}/${o.capacidade_maxima} (${o.vagas_disponiveis} livres)<br/>
      📞 ${esc(o.telefone)}<br/>
      <a href="${esc(o.rota_url)}" target="_blank" rel="noopener">Traçar rota</a>
    `);
    circle.addTo(state.mapLayerGroup);
  });

  // Pins dos animais na rua
  state.sinalizacoes.forEach((s) => {
    const acolhido = s.status_resgate === "Recolhido pela ONG";
    const marker = L.circleMarker([s.latitude, s.longitude], {
      radius: 8,
      color: acolhido ? "#1d4ed8" : "#c2410c",
      fillColor: acolhido ? "#3b82f6" : "#ea580c",
      fillOpacity: 0.9,
    });
    marker.bindPopup(`
      <strong>🐾 ${esc(s.pet_nome)} (${esc(s.pet_especie)})</strong><br/>
      Bairro: ${esc(s.bairro)}<br/>
      Condição: ${esc(s.condicao_aparente)}<br/>
      Status: <strong>${esc(s.status_resgate)}</strong>
    `);
    marker.addTo(state.mapLayerGroup);
  });
}

async function carregarRuaEMapa() {
  const data = await api("/api/rua/sinalizacoes");
  state.sinalizacoes = data.sinalizacoes || [];

  const tbody = document.querySelector("#tabelaRelatorioBairros tbody");
  tbody.innerHTML = (data.relatorio_bairros || [])
    .map(
      (b) => `
      <tr>
        <td><strong>${esc(b.bairro)}</strong></td>
        <td>${esc(b.cidade)}</td>
        <td>${b.total_sinalizacoes}</td>
        <td>${b.aguardando_resgate}</td>
        <td>${b.acolhidos_por_ong}</td>
      </tr>`
    )
    .join("");

  const grid = document.getElementById("listaSinalizacoesRua");
  grid.innerHTML = state.sinalizacoes
    .map(
      (s) => `
      <article class="street-card">
        <img src="${esc(s.foto_url)}" alt="Animal sinalizado ${esc(s.pet_nome)}" />
        <div class="card-pad">
          <div class="tinder-title-row">
            <strong>${esc(s.pet_nome)} (${esc(s.pet_especie)})</strong>
            <span class="pet-code">${esc(s.microchip_registro || "")}</span>
          </div>
          <span class="pill">${esc(s.status_resgate)}</span>
          <p class="small-muted">📍 <strong>${esc(s.bairro)}</strong> — ${esc(s.endereco_referencia)}</p>
          <p class="small-muted">🩺 ${esc(s.condicao_aparente)}</p>
          <p class="small-muted">🏥 ONG próxima: <strong>${esc(s.ong_nome || "-")}</strong></p>
          <div class="head-btns mt-sm">
            <button type="button" class="btn btn-xs btn-secondary" data-ver-pet="${s.id_pet}">Ver Perfil</button>
            <a href="${esc(s.ong_rota_url)}" target="_blank" rel="noopener" class="btn btn-xs btn-secondary">Rota ONG</a>
            ${
              s.status_resgate !== "Recolhido pela ONG"
                ? `<button type="button" class="btn btn-xs btn-primary" data-acolher-rua="${s.id_sinalizacao}">🚑 ONG Acolher</button>`
                : ""
            }
          </div>
        </div>
      </article>`
    )
    .join("");

  initOrRefreshMap();
  renderFilasPainelOng();
}

/* =========================================================================
   4. ONGS, CAPACIDADE, DOAÇÕES & PAINEL OPERACIONAL
   ========================================================================= */
async function carregarOngs() {
  const data = await api("/api/ongs");
  state.ongs = data.ongs || [];

  const optsHtml = state.ongs
    .map((o) => `<option value="${o.id_ong}">${esc(o.nome)} (${o.vagas_ocupadas}/${o.capacidade_maxima})</option>`)
    .join("");

  document.getElementById("selectOngAtiva").innerHTML = optsHtml;
  document.getElementById("selectOngGerenciada").innerHTML = optsHtml;
  document.getElementById("petOngId").innerHTML = `<option value="">Sem vínculo com ONG (Tutor)</option>${optsHtml}`;

  if (!state.ongs.some((o) => o.id_ong === Number(state.ongAtivaId)) && state.ongs[0]) {
    state.ongAtivaId = state.ongs[0].id_ong;
  }
  document.getElementById("selectOngAtiva").value = state.ongAtivaId;
  document.getElementById("selectOngGerenciada").value = state.ongAtivaId;

  const grid = document.getElementById("gridOngs");
  grid.innerHTML = state.ongs
    .map((o) => {
      const fillClass = o.taxa_ocupacao_pct >= 100 ? "full" : o.taxa_ocupacao_pct >= 85 ? "warn" : "";
      const whatsLink = o.whatsapp ? `https://wa.me/${encodeURIComponent(o.whatsapp)}` : "";
      return `
        <article class="ong-card">
          <div class="tinder-title-row">
            <h3>${esc(o.nome)}</h3>
            <span class="pill">${esc(o.status_recepcao)}</span>
          </div>
          <p class="small-muted">📍 ${esc(o.endereco)}</p>
          <p class="small-muted">🕒 ${esc(o.horario_recepcao)}</p>
          <p class="small-muted">📞 <strong>${esc(o.telefone)}</strong></p>

          <div>
            <div class="tinder-title-row" style="font-size:0.81rem;">
              <span>Capacidade: <strong>${o.vagas_ocupadas}/${o.capacidade_maxima}</strong></span>
              <span><strong>${o.vagas_disponiveis} vagas livres</strong> (${o.taxa_ocupacao_pct}%)</span>
            </div>
            <div class="cap-bar mt-sm">
              <div class="cap-fill ${fillClass}" style="width:${Math.min(o.taxa_ocupacao_pct, 100)}%"></div>
            </div>
          </div>

          <div class="pix-box">
            <strong>💝 Como Doar:</strong> ${esc(o.como_doar)}<br/>
            <span>Chave PIX: <code>${esc(o.chave_pix)}</code></span>
            <button type="button" class="btn btn-xs btn-secondary" data-copy-pix="${esc(o.chave_pix)}">Copiar PIX</button><br/>
            <span>📦 Insumos urgentes: ${esc(o.insumos_prioritarios || "-")}</span>
          </div>

          <div class="head-btns mt-sm">
            <a href="${esc(o.rota_url)}" target="_blank" rel="noopener" class="btn btn-sm btn-primary">🗺️ Traçar Rota</a>
            ${whatsLink ? `<a href="${whatsLink}" target="_blank" rel="noopener" class="btn btn-sm btn-secondary">💬 WhatsApp</a>` : ""}
            <button type="button" class="btn btn-sm btn-secondary" data-gerenciar-ong="${o.id_ong}">⚙️ Gerenciar</button>
          </div>
        </article>`;
    })
    .join("");

  preencherFormGestaoOng();
  atualizarModoUI();
}

function preencherFormGestaoOng() {
  const ong = state.ongs.find((o) => o.id_ong === Number(state.ongAtivaId));
  if (!ong) return;
  document.getElementById("tituloPainelOng").textContent = `🏥 Gestão Operacional — ${ong.nome}`;
  document.getElementById("ongEditCap").value = ong.capacidade_maxima;
  document.getElementById("ongEditOcup").value = ong.vagas_ocupadas;
  document.getElementById("ongEditStatus").value = ong.status_recepcao;
  document.getElementById("ongEditHorario").value = ong.horario_recepcao;
  document.getElementById("ongEditTelefone").value = ong.telefone;
  document.getElementById("ongEditPix").value = ong.chave_pix;
  document.getElementById("ongEditInsumos").value = ong.insumos_prioritarios || "";
  renderFilasPainelOng();
}

async function renderFilasPainelOng() {
  const ongId = Number(state.ongAtivaId);
  const pendentesRua = state.sinalizacoes.filter((s) => s.status_resgate !== "Recolhido pela ONG");
  const boxRua = document.getElementById("filaResgatesOng");
  boxRua.innerHTML = pendentesRua.length
    ? pendentesRua
        .map(
          (s) => `
        <div class="queue-item">
          <strong>🐾 ${esc(s.pet_nome)} (${esc(s.pet_especie)}) — ${esc(s.bairro)}</strong>
          <span>${esc(s.condicao_aparente)} • ${esc(s.endereco_referencia)}</span>
          <button type="button" class="btn btn-xs btn-primary" data-acolher-rua="${s.id_sinalizacao}">
            🚑 Acolher nesta ONG
          </button>
        </div>`
        )
        .join("")
    : `<p class="small-muted">Nenhum chamado de rua pendente no momento.</p>`;

  const visitasData = await api(`/api/adocoes/interesses?id_ong=${ongId}`);
  const visitas = visitasData.interesses || [];
  const boxVisitas = document.getElementById("filaVisitasOng");
  boxVisitas.innerHTML = visitas.length
    ? visitas
        .map(
          (v) => `
        <div class="queue-item">
          <strong>💚 Pet: ${esc(v.pet_nome)} • Interessado: ${esc(v.nome_interessado)}</strong>
          <span>📅 Visita: ${esc(v.data_visita_sugerida)} • 📞 ${esc(v.telefone)}</span>
          <span>Motivo: ${esc(v.motivo_busca)}</span>
          <span class="pill">${esc(v.status_visita)}</span>
          ${
            v.status_visita !== "Adoção Concluída"
              ? `<button type="button" class="btn btn-xs btn-primary" data-confirmar-adocao="${v.id_interesse}">
                  ✅ Confirmar Adoção + Termo Assinado
                </button>`
              : ""
          }
        </div>`
        )
        .join("")
    : `<p class="small-muted">Nenhuma visita presencial agendada para esta ONG ainda.</p>`;
}

/* =========================================================================
   5. PERFIL COMPLETO DO PET & CARTEIRA DE VACINAÇÃO
   ========================================================================= */
async function carregarCatalogoPets(busca = "") {
  const q = busca ? `?busca=${encodeURIComponent(busca)}` : "";
  const data = await api(`/api/pets${q}`);
  state.todosPets = data.pets || [];

  const selectMural = document.getElementById("muralPetId");
  selectMural.innerHTML =
    `<option value="">Postagem geral da ONG / Comunidade</option>` +
    state.todosPets.map((p) => `<option value="${p.id_pet}">${esc(p.nome)} (${esc(p.especie)})</option>`).join("");

  const grid = document.getElementById("gridTodosPets");
  grid.innerHTML = state.todosPets
    .map(
      (p) => `
      <article class="pet-mini-card">
        <img src="${esc(p.foto_url)}" alt="${esc(p.nome)}" />
        <div class="card-pad">
          <div class="tinder-title-row">
            <strong>${esc(p.nome)}</strong>
            <span class="pet-code">${esc(p.microchip_registro || "")}</span>
          </div>
          <div class="pet-pills">
            <span class="pill">${esc(p.especie)} • ${esc(p.status_adocao)}</span>
            <span class="pill pill-health">💉 ${p.total_vacinas || 0} registros</span>
          </div>
          <p class="small-muted">🩺 ${esc(p.status_saude)}</p>
          ${p.proxima_vacina ? `<p class="small-muted">📅 Próxima dose: <strong>${esc(p.proxima_vacina)}</strong></p>` : ""}
          <button type="button" class="btn btn-sm btn-primary mt-sm" data-ver-pet="${p.id_pet}">
            💉 Abrir Carteira &amp; Registro
          </button>
        </div>
      </article>`
    )
    .join("");
}

async function abrirProntuarioPet(idPet) {
  const p = await api(`/api/pets/${idPet}`);
  document.getElementById("vacinaIdPet").value = p.id_pet;
  document.getElementById("vacinaData").value = new Date().toISOString().slice(0, 10);
  document.getElementById("prontuarioTitulo").textContent =
    `💉 Carteira Digital — ${p.nome} (${p.microchip_registro || `ID #${p.id_pet}`})`;

  const vacinasHtml = (p.vacinas || []).length
    ? `<table class="data-table mt-sm">
        <thead><tr><th>Tipo</th><th>Item</th><th>Clínica/Lote</th><th>Aplicação</th><th>Próxima Dose</th></tr></thead>
        <tbody>
          ${p.vacinas
            .map(
              (v) => `
            <tr>
              <td><span class="pill">${esc(v.tipo_registro)}</span></td>
              <td><strong>${esc(v.nome_item)}</strong></td>
              <td>${esc(v.lote_ou_clinica || "-")}</td>
              <td>${esc(v.data_aplicacao)}</td>
              <td>${esc(v.proxima_dose || "Concluído")}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>`
    : `<p class="small-muted mt-sm">Nenhuma vacina ou exame registrado ainda. Use o formulário abaixo para iniciar a carteira.</p>`;

  const cuidadosHtml = (p.cuidados || []).length
    ? `<ul class="steps-list mt-sm">
        ${p.cuidados
          .map(
            (c) =>
              `<li><strong>${esc(c.data_atendimento)}</strong> — ${esc(c.descricao_atividade)} <em>(${esc(c.voluntario_nome)})</em></li>`
          )
          .join("")}
      </ul>`
    : "";

  document.getElementById("prontuarioConteudo").innerHTML = `
    <div class="form-row" style="align-items:center;">
      <img src="${esc(p.foto_url)}" alt="${esc(p.nome)}" style="width:100%;max-height:190px;object-fit:cover;border-radius:12px;" />
      <div>
        <div class="pet-pills">
          <span class="pill">${esc(p.especie)} • ${esc(p.raca || "SRD")}</span>
          <span class="pill">${esc(p.porte)} • ${esc(p.sexo)}</span>
          <span class="pill">${p.castrado ? "✂️ Castrado" : "Não castrado"}</span>
          <span class="pill pill-health">${esc(p.status_adocao)}</span>
        </div>
        <p class="mt-sm"><strong>Saúde:</strong> ${esc(p.status_saude)}</p>
        <p><strong>Afinidade Emocional:</strong> ${esc(p.perfil_emocional || "-")}</p>
        <p><strong>ONG / Origem:</strong> ${esc(p.ong_nome || p.origem_cadastro || "-")}</p>
        <p class="small-muted mt-sm">${esc(p.historia || "")}</p>
      </div>
    </div>
    <h4 class="mt-md">📋 Carteira de Vacinas, Vermífugos e Consultas</h4>
    ${vacinasHtml}
    ${cuidadosHtml ? `<h4 class="mt-md">🤝 Histórico de Cuidados Voluntários</h4>${cuidadosHtml}` : ""}
  `;
  document.getElementById("modalProntuario").showModal();
}

/* =========================================================================
   6. COMUNIDADE (FOTOS & COMENTÁRIOS) + TRANSPARÊNCIA SQL
   ========================================================================= */
async function carregarMural() {
  const data = await api("/api/comunidade/mural");
  const feed = document.getElementById("feedMural");
  feed.innerHTML = (data.postagens || [])
    .map(
      (post) => `
      <article class="post-card">
        <div class="post-head">
          <div>
            <strong>${esc(post.autor_nome)}</strong>
            <span class="pill">${esc(post.autor_tipo)}</span>
            ${post.pet_nome ? `<span class="pill pill-health">🐾 ${esc(post.pet_nome)}</span>` : ""}
          </div>
          <span class="small-muted">${esc(post.criado_em || "")}</span>
        </div>
        <p>${esc(post.legenda)}</p>
        ${post.foto_url ? `<img src="${esc(post.foto_url)}" alt="Foto publicada no mural" class="post-photo" />` : ""}
        <div>
          <button type="button" class="btn btn-xs btn-secondary" data-curtir-post="${post.id_postagem}">
            ❤️ Apoiar (${post.curtidas})
          </button>
        </div>
        <div class="comments-box">
          ${(post.comentarios || [])
            .map(
              (c) =>
                `<div class="comment-line"><strong>${esc(c.autor_nome)}</strong> <span class="small-muted">(${esc(c.autor_tipo)})</span>: ${esc(c.texto)}</div>`
            )
            .join("")}
          <form class="comment-form" data-comentar-post="${post.id_postagem}">
            <input type="text" name="autor" placeholder="Seu nome" style="max-width:130px;" required />
            <input type="text" name="texto" placeholder="Escreva um comentário..." required />
            <button type="submit" class="btn btn-xs btn-primary">Enviar</button>
          </form>
        </div>
      </article>`
    )
    .join("");
}

async function carregarCampanhasESql() {
  const campData = await api("/api/campanhas");
  const campList = document.getElementById("listaCampanhas");
  const campSelect = document.getElementById("doacaoCampanha");

  campSelect.innerHTML =
    `<option value="">Doação Livre / Caixa Geral da ONG</option>` +
    (campData.campanhas || [])
      .map((c) => `<option value="${c.id_campanha}">${esc(c.titulo)} (${esc(c.status_campanha)})</option>`)
      .join("");

  campList.innerHTML = (campData.campanhas || [])
    .map((c) => {
      const pct = Math.min(Math.round((c.total_arrecadado / c.meta_financeira) * 100), 100);
      return `
        <div class="queue-item">
          <div class="tinder-title-row">
            <strong>${esc(c.titulo)}</strong>
            <span class="pill">${esc(c.status_campanha)}</span>
          </div>
          <span class="small-muted">Arrecadado: <strong>R$ ${Number(c.total_arrecadado).toLocaleString("pt-BR", { minimumFractionDigits: 2 })}</strong> de R$ ${Number(c.meta_financeira).toLocaleString("pt-BR", { minimumFractionDigits: 2 })} (${pct}%)</span>
          <div class="cap-bar"><div class="cap-fill" style="width:${pct}%"></div></div>
        </div>`;
    })
    .join("");

  const sqlData = await api("/api/impacto-sql");
  state.consultasSql = sqlData.consultas || [];
  const sel = document.getElementById("selectConsultaSql");
  sel.innerHTML = state.consultasSql
    .map((q, idx) => `<option value="${idx}">${esc(q.titulo)}</option>`)
    .join("");
  renderConsultaSqlSelecionada(0);
}

function renderConsultaSqlSelecionada(idx) {
  const item = state.consultasSql[idx];
  if (!item) return;
  document.getElementById("codigoConsultaSql").textContent = item.sql;
  const thead = document.querySelector("#tabelaConsultaSql thead");
  const tbody = document.querySelector("#tabelaConsultaSql tbody");
  if (!item.linhas.length) {
    thead.innerHTML = "";
    tbody.innerHTML = `<tr><td class="small-muted">Nenhum registro retornado.</td></tr>`;
    return;
  }
  thead.innerHTML = `<tr>${item.colunas.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>`;
  tbody.innerHTML = item.linhas
    .map((row) => `<tr>${item.colunas.map((c) => `<td>${esc(row[c])}</td>`).join("")}</tr>`)
    .join("");
}

/* =========================================================================
   7. EVENTOS E INICIALIZAÇÃO
   ========================================================================= */
async function refreshTudo() {
  await Promise.all([
    carregarResumo(),
    carregarOngs(),
    carregarDeckAdocao(),
    carregarSaudeEmocional(),
    carregarCatalogoPets(document.getElementById("buscaPetCarteira").value),
    carregarRuaEMapa(),
    carregarMural(),
    carregarCampanhasESql(),
  ]);
  atualizarSugestaoOngProxima();
}

document.addEventListener("DOMContentLoaded", () => {
  // Navegação de abas
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  // Alternador Cidadão / Perfil ONG
  document.getElementById("btnModoCidadao").addEventListener("click", () => {
    state.modo = "cidadao";
    atualizarModoUI();
  });
  document.getElementById("btnModoOng").addEventListener("click", () => {
    state.modo = "ong";
    atualizarModoUI();
  });
  document.getElementById("btnIrPainelOng").addEventListener("click", () => {
    switchTab("tabOngs");
    document.getElementById("painelOperacionalOng").scrollIntoView({ behavior: "smooth" });
  });
  document.getElementById("selectOngAtiva").addEventListener("change", (e) => {
    state.ongAtivaId = Number(e.target.value);
    document.getElementById("selectOngGerenciada").value = state.ongAtivaId;
    preencherFormGestaoOng();
    atualizarModoUI();
  });
  document.getElementById("selectOngGerenciada").addEventListener("change", (e) => {
    state.ongAtivaId = Number(e.target.value);
    document.getElementById("selectOngAtiva").value = state.ongAtivaId;
    preencherFormGestaoOng();
    atualizarModoUI();
  });

  // Filtros do Tinder Deck
  document.querySelectorAll(".filter-bar .chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".filter-bar .chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      state.filtroEspecie = chip.dataset.filterEspecie || "";
      state.filtroEmocional = chip.dataset.filterEmocional || "";
      carregarDeckAdocao();
    });
  });

  // Controles do Tinder Deck
  document.getElementById("btnRewindDeck").addEventListener("click", () => {
    state.deckIndex = 0;
    renderCardAtual();
  });
  document.getElementById("btnSkipCard").addEventListener("click", () => {
    if (state.deckIndex < state.deckPets.length) {
      state.deckIndex += 1;
      renderCardAtual();
    }
  });
  document.getElementById("btnInfoCard").addEventListener("click", () => {
    const pet = state.deckPets[state.deckIndex];
    if (pet) abrirProntuarioPet(pet.id_pet);
  });
  document.getElementById("btnLoveCard").addEventListener("click", () => {
    const pet = state.deckPets[state.deckIndex];
    if (pet) abrirModalAdocao(pet);
  });

  // Saúde Emocional / Parecer Médico
  document.getElementById("btnVerRelatoMedico").addEventListener("click", () => {
    document.getElementById("medicalBox").scrollIntoView({ behavior: "smooth" });
  });
  document.getElementById("btnNovoRelatoMedico").addEventListener("click", () => {
    document.getElementById("modalRelatoMedico").showModal();
  });
  document.getElementById("formRelatoMedico").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/saude-emocional", {
        method: "POST",
        body: {
          nome_profissional: document.getElementById("medNome").value,
          registro_conselho: document.getElementById("medRegistro").value,
          especialidade: document.getElementById("medEsp").value,
          titulo: document.getElementById("medTitulo").value,
          depoimento: document.getElementById("medDepoimento").value,
        },
      });
      document.getElementById("modalRelatoMedico").close();
      e.target.reset();
      await carregarSaudeEmocional();
      toast("Parecer médico publicado com sucesso!");
    } catch (err) {
      toast(err.message, "err");
    }
  });

  // Upload Foto na Rua & GPS
  document.getElementById("inputFotoRua").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      document.getElementById("statusUploadRua").textContent = "Enviando foto...";
      document.getElementById("previewFotoRuaWrap").classList.remove("hidden");
      document.getElementById("previewFotoRua").src = URL.createObjectURL(file);
      state.fotoRuaUploadedUrl = await uploadImagem(file);
      document.getElementById("statusUploadRua").textContent = "✅ Foto anexada ao perfil";
    } catch (err) {
      toast(err.message, "err");
    }
  });

  document.getElementById("btnUsarGps").addEventListener("click", () => {
    if (!navigator.geolocation) {
      toast("Geolocalização não suportada neste navegador; clique direto no mapa.", "err");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        document.getElementById("ruaLat").value = pos.coords.latitude.toFixed(6);
        document.getElementById("ruaLng").value = pos.coords.longitude.toFixed(6);
        if (state.map) state.map.setView([pos.coords.latitude, pos.coords.longitude], 15);
        atualizarSugestaoOngProxima();
        toast("Localização GPS capturada!");
      },
      () => toast("Permissão de GPS negada; clique no mapa para marcar o ponto.", "err")
    );
  });

  ["ruaLat", "ruaLng"].forEach((id) => {
    document.getElementById(id).addEventListener("change", atualizarSugestaoOngProxima);
  });

  document.getElementById("formRua").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/rua/sinalizacoes", {
        method: "POST",
        body: {
          nome_pet: document.getElementById("ruaNomePet").value,
          especie: document.getElementById("ruaEspecie").value,
          porte: document.getElementById("ruaPorte").value,
          condicao_aparente: document.getElementById("ruaCondicao").value,
          bairro: document.getElementById("ruaBairro").value,
          cidade: document.getElementById("ruaCidade").value,
          endereco_referencia: document.getElementById("ruaReferencia").value,
          latitude: parseFloat(document.getElementById("ruaLat").value),
          longitude: parseFloat(document.getElementById("ruaLng").value),
          reportado_por: document.getElementById("ruaReportadoPor").value,
          telefone_contato: document.getElementById("ruaTelefone").value,
          observacoes: document.getElementById("ruaObs").value,
          solicitar_resgate: document.getElementById("ruaSolicitarResgate").checked,
          foto_url: state.fotoRuaUploadedUrl,
        },
      });
      state.fotoRuaUploadedUrl = "";
      document.getElementById("previewFotoRuaWrap").classList.add("hidden");
      e.target.reset();
      document.getElementById("ruaCidade").value = "Recife - PE";
      document.getElementById("ruaLat").value = "-8.0578";
      document.getElementById("ruaLng").value = "-34.8829";
      await refreshTudo();
      toast(`${res.mensagem} (${res.registro_pet})`);
    } catch (err) {
      toast(err.message, "err");
    }
  });

  // Upload Foto Novo Pet & Criação de Perfil
  document.getElementById("inputFotoNovoPet").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      document.getElementById("previewNovoPetWrap").classList.remove("hidden");
      document.getElementById("previewNovoPet").src = URL.createObjectURL(file);
      state.fotoNovoPetUploadedUrl = await uploadImagem(file);
      toast("Foto do pet carregada!");
    } catch (err) {
      toast(err.message, "err");
    }
  });

  document.getElementById("formNovoPet").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const origem = document.getElementById("petOrigem").value;
      const created = await api("/api/pets", {
        method: "POST",
        body: {
          nome: document.getElementById("petNome").value,
          origem_cadastro: origem,
          especie: document.getElementById("petEspecie").value,
          porte: document.getElementById("petPorte").value,
          sexo: document.getElementById("petSexo").value,
          idade_estimada: document.getElementById("petIdade").value,
          raca: document.getElementById("petRaca").value,
          microchip_registro: document.getElementById("petRegistro").value,
          id_ong: document.getElementById("petOngId").value || null,
          perfil_emocional: document.getElementById("petPerfilEmocional").value,
          status_saude: document.getElementById("petSaude").value,
          vacina_inicial: document.getElementById("petVacinaInicial").value,
          proxima_dose: document.getElementById("petProximaDose").value,
          historia: document.getElementById("petHistoria").value,
          castrado: document.getElementById("petCastrado").checked,
          foto_url: state.fotoNovoPetUploadedUrl,
        },
      });
      state.fotoNovoPetUploadedUrl = "";
      document.getElementById("previewNovoPetWrap").classList.add("hidden");
      e.target.reset();
      await refreshTudo();
      toast(`Perfil de ${created.nome} (${created.microchip_registro}) criado!`);
    } catch (err) {
      toast(err.message, "err");
    }
  });

  document.getElementById("buscaPetCarteira").addEventListener("input", (e) => {
    carregarCatalogoPets(e.target.value);
  });

  // Adicionar Vacina à Carteira Digital
  document.getElementById("formNovaVacina").addEventListener("submit", async (e) => {
    e.preventDefault();
    const idPet = document.getElementById("vacinaIdPet").value;
    try {
      await api(`/api/pets/${idPet}/vacinas`, {
        method: "POST",
        body: {
          tipo_registro: document.getElementById("vacinaTipo").value,
          nome_item: document.getElementById("vacinaNome").value,
          lote_ou_clinica: document.getElementById("vacinaClinica").value,
          data_aplicacao: document.getElementById("vacinaData").value,
          proxima_dose: document.getElementById("vacinaProxima").value,
        },
      });
      document.getElementById("vacinaNome").value = "";
      document.getElementById("vacinaClinica").value = "";
      document.getElementById("vacinaProxima").value = "";
      await abrirProntuarioPet(idPet);
      await carregarCatalogoPets(document.getElementById("buscaPetCarteira").value);
      toast("Registro adicionado à carteira do pet!");
    } catch (err) {
      toast(err.message, "err");
    }
  });

  // Agendar Visita Presencial na ONG (Modal Tinder)
  document.getElementById("formInteresseAdocao").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/adocoes/interesses", {
        method: "POST",
        body: {
          id_pet: document.getElementById("adocaoIdPet").value,
          nome_interessado: document.getElementById("adocaoNome").value,
          telefone: document.getElementById("adocaoTelefone").value,
          cpf: document.getElementById("adocaoCpf").value,
          data_visita_sugerida: document.getElementById("adocaoDataVisita").value,
          motivo_busca: document.getElementById("adocaoMotivo").value,
          observacoes: document.getElementById("adocaoObs").value,
          acompanhamento_medico_ciente: document.getElementById("adocaoCienteMedico").checked,
        },
      });
      document.getElementById("modalAdotar").close();
      e.target.reset();
      await renderFilasPainelOng();
      await carregarResumo();
      toast(res.mensagem);
    } catch (err) {
      toast(err.message, "err");
    }
  });

  // Gestão Operacional da ONG
  document.getElementById("formGestaoOng").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api(`/api/ongs/${state.ongAtivaId}`, {
        method: "PUT",
        body: {
          capacidade_maxima: Number(document.getElementById("ongEditCap").value),
          vagas_ocupadas: Number(document.getElementById("ongEditOcup").value),
          status_recepcao: document.getElementById("ongEditStatus").value,
          horario_recepcao: document.getElementById("ongEditHorario").value,
          telefone: document.getElementById("ongEditTelefone").value,
          chave_pix: document.getElementById("ongEditPix").value,
          insumos_prioritarios: document.getElementById("ongEditInsumos").value,
        },
      });
      await refreshTudo();
      toast("Recepção e capacidade da ONG atualizadas!");
    } catch (err) {
      toast(err.message, "err");
    }
  });

  // Nova ONG
  document.getElementById("btnAbrirNovaOng").addEventListener("click", () => {
    document.getElementById("modalNovaOng").showModal();
  });
  document.getElementById("formNovaOng").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/ongs", {
        method: "POST",
        body: {
          nome: document.getElementById("novaOngNome").value,
          cnpj: document.getElementById("novaOngCnpj").value,
          bairro: document.getElementById("novaOngBairro").value,
          cidade: document.getElementById("novaOngCidade").value,
          endereco: document.getElementById("novaOngEndereco").value,
          latitude: parseFloat(document.getElementById("novaOngLat").value),
          longitude: parseFloat(document.getElementById("novaOngLng").value),
          telefone: document.getElementById("novaOngTel").value,
          capacidade_maxima: Number(document.getElementById("novaOngCap").value),
          chave_pix: document.getElementById("novaOngPix").value,
          insumos_prioritarios: document.getElementById("novaOngInsumos").value,
        },
      });
      document.getElementById("modalNovaOng").close();
      e.target.reset();
      await refreshTudo();
      toast("Nova ONG cadastrada na rede AuroraPet!");
    } catch (err) {
      toast(err.message, "err");
    }
  });

  // Doação Transparente
  ["btnAbrirModalDoacao", "btnDoarRapido"].forEach((id) => {
    document.getElementById(id).addEventListener("click", () => {
      document.getElementById("modalDoacao").showModal();
    });
  });
  document.getElementById("formDoacao").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api("/api/doacoes", {
        method: "POST",
        body: {
          nome_doador: document.getElementById("doacaoNome").value,
          cpf_cnpj: document.getElementById("doacaoDoc").value,
          valor: parseFloat(document.getElementById("doacaoValor").value),
          forma_pagamento: document.getElementById("doacaoForma").value,
          id_campanha: document.getElementById("doacaoCampanha").value || null,
        },
      });
      document.getElementById("modalDoacao").close();
      await refreshTudo();
      toast(res.mensagem);
    } catch (err) {
      toast(err.message, "err");
    }
  });

  // Mural Social (Postagem com Foto + Comentários)
  document.getElementById("formPostMural").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      let fotoUrl = "";
      const file = document.getElementById("inputFotoMural").files[0];
      if (file) {
        fotoUrl = await uploadImagem(file);
      }
      await api("/api/comunidade/mural", {
        method: "POST",
        body: {
          autor_nome: document.getElementById("muralAutorNome").value,
          autor_tipo: document.getElementById("muralAutorTipo").value,
          id_ong: state.modo === "ong" ? state.ongAtivaId : null,
          id_pet: document.getElementById("muralPetId").value || null,
          legenda: document.getElementById("muralLegenda").value,
          foto_url: fotoUrl,
        },
      });
      document.getElementById("muralLegenda").value = "";
      document.getElementById("inputFotoMural").value = "";
      await carregarMural();
      toast("Publicação enviada para o mural!");
    } catch (err) {
      toast(err.message, "err");
    }
  });

  document.getElementById("selectConsultaSql").addEventListener("change", (e) => {
    renderConsultaSqlSelecionada(Number(e.target.value));
  });

  // Delegação Global de Cliques & Submits Dinâmicos
  document.body.addEventListener("click", async (e) => {
    const closeBtn = e.target.closest("[data-close-modal]");
    if (closeBtn) {
      document.getElementById(closeBtn.dataset.closeModal).close();
      return;
    }

    const verPetBtn = e.target.closest("[data-ver-pet]");
    if (verPetBtn) {
      abrirProntuarioPet(verPetBtn.dataset.verPet);
      return;
    }

    const copyPixBtn = e.target.closest("[data-copy-pix]");
    if (copyPixBtn) {
      navigator.clipboard?.writeText(copyPixBtn.dataset.copyPix);
      toast("Chave PIX copiada!");
      return;
    }

    const gerenciarOngBtn = e.target.closest("[data-gerenciar-ong]");
    if (gerenciarOngBtn) {
      state.modo = "ong";
      state.ongAtivaId = Number(gerenciarOngBtn.dataset.gerenciarOng);
      document.getElementById("selectOngAtiva").value = state.ongAtivaId;
      document.getElementById("selectOngGerenciada").value = state.ongAtivaId;
      preencherFormGestaoOng();
      atualizarModoUI();
      document.getElementById("painelOperacionalOng").scrollIntoView({ behavior: "smooth" });
      return;
    }

    const acolherBtn = e.target.closest("[data-acolher-rua]");
    if (acolherBtn) {
      try {
        const res = await api(`/api/rua/sinalizacoes/${acolherBtn.dataset.acolherRua}/acolher`, {
          method: "POST",
          body: { id_ong: state.ongAtivaId },
        });
        await refreshTudo();
        toast(res.mensagem);
      } catch (err) {
        toast(err.message, "err");
      }
      return;
    }

    const confAdocaoBtn = e.target.closest("[data-confirmar-adocao]");
    if (confAdocaoBtn) {
      try {
        const res = await api(`/api/adocoes/interesses/${confAdocaoBtn.dataset.confirmarAdocao}/confirmar`, {
          method: "POST",
        });
        await refreshTudo();
        toast(res.mensagem);
      } catch (err) {
        toast(err.message, "err");
      }
      return;
    }

    const curtirBtn = e.target.closest("[data-curtir-post]");
    if (curtirBtn) {
      await api(`/api/comunidade/mural/${curtirBtn.dataset.curtirPost}/curtir`, { method: "POST" });
      await carregarMural();
    }
  });

  document.body.addEventListener("submit", async (e) => {
    const commentForm = e.target.closest("[data-comentar-post]");
    if (!commentForm) return;
    e.preventDefault();
    const idPost = commentForm.dataset.comentarPost;
    const autor = commentForm.elements.autor.value;
    const texto = commentForm.elements.texto.value;
    try {
      await api(`/api/comunidade/mural/${idPost}/comentarios`, {
        method: "POST",
        body: {
          autor_nome: autor,
          autor_tipo: state.modo === "ong" ? "ONG" : "Comunidade",
          texto,
        },
      });
      await carregarMural();
      toast("Comentário publicado!");
    } catch (err) {
      toast(err.message, "err");
    }
  });

  refreshTudo().catch((err) => toast(err.message, "err"));
});
