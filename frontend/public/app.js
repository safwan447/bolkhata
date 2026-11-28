const state = {
  pendingTransaction: null,
  highlightedCustomer: null,
  activeModalCustomerId: null,
  isListening: false,
  recognition: null,
};

const els = {
  reportingDate: document.getElementById("reporting-date"),
  engineBadge: document.getElementById("engine-badge"),
  langSelect: document.getElementById("lang-select"),
  kpiPending: document.getElementById("kpi-pending"),
  kpiPendingMeta: document.getElementById("kpi-pending-meta"),
  kpiCollected: document.getElementById("kpi-collected"),
  kpiCollectedMeta: document.getElementById("kpi-collected-meta"),
  kpiCreditToday: document.getElementById("kpi-credit-today"),
  micBtn: document.getElementById("mic-btn"),
  micBtnLabel: document.getElementById("mic-btn-label"),
  transcriptText: document.getElementById("transcript-text"),
  assistantReply: document.getElementById("assistant-reply"),
  confirmBanner: document.getElementById("confirm-banner"),
  confirmSummary: document.getElementById("confirm-summary"),
  btnConfirmYes: document.getElementById("btn-confirm-yes"),
  btnConfirmNo: document.getElementById("btn-confirm-no"),
  manualForm: document.getElementById("manual-form"),
  manualInput: document.getElementById("manual-input"),
  customerTbody: document.getElementById("customer-tbody"),
  txList: document.getElementById("tx-list"),
  reminderModal: document.getElementById("reminder-modal"),
  modalTitle: document.getElementById("modal-title"),
  modalPhone: document.getElementById("modal-phone"),
  phoneError: document.getElementById("phone-error"),
  btnSavePhone: document.getElementById("btn-save-phone"),
  modalMessage: document.getElementById("modal-message"),
  modalClose: document.getElementById("modal-close"),
  btnCopyMsg: document.getElementById("btn-copy-msg"),
  btnOpenWa: document.getElementById("btn-open-wa"),
};

function formatINR(amount) {
  return "₹" + Number(amount || 0).toLocaleString("en-IN");
}

function formatDisplayPhone(phone) {
  if (!phone) return "Add number";
  return phone.startsWith("91") && phone.length === 12
    ? `+91 ${phone.slice(2)}`
    : phone;
}

function buildWhatsAppLink(rawPhone, message) {
  const digits = (rawPhone || "").replace(/\D/g, "");
  const normalized = digits.length === 10 ? `91${digits}` : digits;
  const encoded = encodeURIComponent(message);
  return normalized ? `https://wa.me/${normalized}?text=${encoded}` : "#";
}

function showPhoneError(msg) {
  els.phoneError.textContent = msg;
  els.phoneError.classList.remove("hidden");
  els.modalPhone.style.borderColor = "var(--danger)";
  els.modalPhone.focus();
}

function clearPhoneError() {
  els.phoneError.textContent = "";
  els.phoneError.classList.add("hidden");
  els.modalPhone.style.borderColor = "";
}

function validatePhoneInput() {
  const digits = els.modalPhone.value.replace(/\D/g, "");
  if (!digits) {
    showPhoneError("Please enter the customer's 10-digit mobile number.");
    return false;
  }
  if (digits.length !== 10) {
    showPhoneError("Mobile number must be exactly 10 digits.");
    return false;
  }
  clearPhoneError();
  return true;
}

function speakText(text) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = els.langSelect.value || "en-IN";
  utterance.rate = 1.02;
  window.speechSynthesis.speak(utterance);
}

async function loadDashboard() {
  const res = await fetch("/api/dashboard");
  const data = await res.json();

  els.engineBadge.textContent = data.engine_mode.includes("LLM") ? "Hybrid LLM" : "Zero-Key Engine";
  els.kpiPending.textContent = formatINR(data.total_pending_udhaar);
  els.kpiPendingMeta.textContent = `${data.active_credit_customers} active accounts`;
  els.kpiCollected.textContent = formatINR(data.collected_today);
  els.kpiCollectedMeta.textContent = `vs ${formatINR(data.collected_yesterday)} yesterday`;
  els.kpiCreditToday.textContent = formatINR(data.credit_issued_today);

  renderCustomers(data.customers);
  renderTransactions(data.recent_transactions);
}

function renderCustomers(customers) {
  els.customerTbody.innerHTML = "";
  customers.forEach((c) => {
    const tr = document.createElement("tr");
    if (
      state.highlightedCustomer &&
      c.name.toLowerCase() === state.highlightedCustomer.toLowerCase()
    ) {
      tr.classList.add("highlighted");
    }

    const balClass = c.balance_due > 0 ? "text-danger" : "text-success";
    const actionLabel = c.balance_due > 0 ? "Remind" : "Edit";

    tr.innerHTML = `
      <td><strong>${c.name}</strong></td>
      <td class="muted">${formatDisplayPhone(c.phone)}</td>
      <td class="num ${balClass}">${formatINR(c.balance_due)}</td>
      <td class="right">
        <button
          type="button"
          class="btn-outline"
          data-id="${c.id}"
          data-name="${c.name}"
          data-phone="${c.phone}"
          data-msg="${encodeURIComponent(c.reminder_message)}"
        >${actionLabel}</button>
      </td>
    `;
    els.customerTbody.appendChild(tr);
  });

  els.customerTbody.querySelectorAll("button[data-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeModalCustomerId = Number(btn.dataset.id);
      els.modalTitle.textContent = `WhatsApp - ${btn.dataset.name}`;
      const rawPhone = btn.dataset.phone || "";
      els.modalPhone.value = rawPhone.startsWith("91") && rawPhone.length === 12 ? rawPhone.slice(2) : rawPhone;
      els.modalMessage.value = decodeURIComponent(btn.dataset.msg);
      els.btnOpenWa.href = buildWhatsAppLink(els.modalPhone.value, els.modalMessage.value);
      clearPhoneError();
      els.reminderModal.classList.remove("hidden");
    });
  });
}

function renderTransactions(transactions) {
  els.txList.innerHTML = "";
  transactions.forEach((tx) => {
    const li = document.createElement("li");
    li.className = "tx-item";
    const isCredit = tx.tx_type === "CREDIT";
    const sign = isCredit ? "+" : "-";
    const cls = isCredit ? "text-danger" : "text-success";
    const tag = isCredit ? "Udhaar" : "Jama";
    const timeOnly = tx.created_at.split(" ")[1] || tx.created_at;

    li.innerHTML = `
      <div>
        <strong>${tx.customer_name}</strong> &middot; <span class="muted">${tag} &middot; ${timeOnly}</span>
      </div>
      <div class="tx-amount ${cls}">${sign}${formatINR(tx.amount)}</div>
    `;
    els.txList.appendChild(li);
  });
}

async function processTranscript(transcript) {
  if (!transcript || !transcript.trim()) return;
  els.transcriptText.textContent = `"${transcript.trim()}"`;

  const res = await fetch("/api/parse", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      transcript: transcript.trim(),
      language: els.langSelect.value,
    }),
  });

  const parsed = await res.json();

  if (parsed.intent === "CONFIRM" && state.pendingTransaction) {
    await commitPendingTransaction();
    return;
  }

  if (parsed.intent === "CANCEL" && state.pendingTransaction) {
    cancelPendingTransaction();
    return;
  }

  els.assistantReply.textContent = parsed.spoken_reply;
  speakText(parsed.spoken_reply);

  if (parsed.intent === "CHECK_BALANCE" && parsed.customer_name) {
    state.highlightedCustomer = parsed.customer_name;
    await loadDashboard();
    return;
  }

  if (parsed.requires_confirmation && parsed.customer_name && parsed.amount) {
    const txType = parsed.intent === "ADD_CREDIT" ? "CREDIT" : "PAYMENT";
    state.pendingTransaction = {
      customer_name: parsed.customer_name,
      tx_type: txType,
      amount: parsed.amount,
      note: transcript.trim(),
    };
    const label = txType === "CREDIT" ? "Udhaar" : "Jama";
    els.confirmSummary.textContent = `${parsed.customer_name}: ${formatINR(parsed.amount)} (${label})`;
    els.confirmBanner.classList.remove("hidden");
  }
}

async function commitPendingTransaction() {
  if (!state.pendingTransaction) return;
  const payload = state.pendingTransaction;
  state.pendingTransaction = null;
  els.confirmBanner.classList.add("hidden");

  await fetch("/api/commit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  state.highlightedCustomer = payload.customer_name;
  const msg = `${payload.customer_name}: ${formatINR(payload.amount)} saved.`;
  els.assistantReply.textContent = msg;
  speakText(msg);
  await loadDashboard();
}

function cancelPendingTransaction() {
  state.pendingTransaction = null;
  els.confirmBanner.classList.add("hidden");
  const msg = "Cancelled.";
  els.assistantReply.textContent = msg;
  speakText(msg);
}

function setupSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    els.micBtnLabel.textContent = "Mic N/A";
    els.micBtn.disabled = true;
    return;
  }

  const recognition = new SpeechRecognition();
  recognition.continuous = false;
  recognition.interimResults = false;

  recognition.onstart = () => {
    state.isListening = true;
    els.micBtn.classList.add("listening");
    els.micBtnLabel.textContent = "Listening...";
  };

  recognition.onresult = (event) => {
    const spoken = event.results[0][0].transcript;
    processTranscript(spoken);
  };

  recognition.onerror = (event) => {
    els.assistantReply.textContent = `Mic error: ${event.error}`;
  };

  recognition.onend = () => {
    state.isListening = false;
    els.micBtn.classList.remove("listening");
    els.micBtnLabel.textContent = "Speak";
  };

  state.recognition = recognition;
}

function toggleListening() {
  if (!state.recognition) return;
  if (state.isListening) {
    state.recognition.stop();
  } else {
    state.recognition.lang = els.langSelect.value || "en-IN";
    state.recognition.start();
  }
}

els.micBtn.addEventListener("click", toggleListening);
els.btnConfirmYes.addEventListener("click", commitPendingTransaction);
els.btnConfirmNo.addEventListener("click", cancelPendingTransaction);

els.manualForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const val = els.manualInput.value;
  els.manualInput.value = "";
  processTranscript(val);
});

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    processTranscript(chip.dataset.cmd);
  });
});

document.addEventListener("keydown", (e) => {
  if (e.code === "Space" && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "TEXTAREA") {
    e.preventDefault();
    toggleListening();
  }
});

// Enforce digits-only up to 10 characters as the user types
els.modalPhone.addEventListener("input", () => {
  const digitsOnly = els.modalPhone.value.replace(/\D/g, "").slice(0, 10);
  if (els.modalPhone.value !== digitsOnly) {
    els.modalPhone.value = digitsOnly;
  }
  if (digitsOnly.length === 10) {
    clearPhoneError();
  }
  els.btnOpenWa.href = buildWhatsAppLink(digitsOnly, els.modalMessage.value);
});

els.modalMessage.addEventListener("input", () => {
  els.btnOpenWa.href = buildWhatsAppLink(els.modalPhone.value, els.modalMessage.value);
});

els.btnSavePhone.addEventListener("click", async () => {
  if (!state.activeModalCustomerId) return;
  if (!validatePhoneInput()) return;

  const digits = els.modalPhone.value.trim();
  els.btnSavePhone.textContent = "Saving...";
  const res = await fetch(`/api/customers/${state.activeModalCustomerId}/phone`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ phone: digits }),
  });

  if (!res.ok) {
    els.btnSavePhone.textContent = "Save Number";
    showPhoneError("Please enter a valid 10-digit mobile number.");
    return;
  }

  const updated = await res.json();
  els.btnOpenWa.href = buildWhatsAppLink(updated.phone, els.modalMessage.value);
  els.btnSavePhone.textContent = "Saved";
  setTimeout(() => (els.btnSavePhone.textContent = "Save Number"), 1200);
  await loadDashboard();
});

els.btnOpenWa.addEventListener("click", (e) => {
  if (!validatePhoneInput()) {
    e.preventDefault();
  }
});

els.modalClose.addEventListener("click", () => els.reminderModal.classList.add("hidden"));
els.btnCopyMsg.addEventListener("click", () => {
  navigator.clipboard.writeText(els.modalMessage.value);
  els.btnCopyMsg.textContent = "Copied";
  setTimeout(() => (els.btnCopyMsg.textContent = "Copy"), 1500);
});

els.reportingDate.textContent = new Date().toLocaleDateString("en-IN", {
  day: "2-digit",
  month: "short",
  year: "numeric",
});
setupSpeechRecognition();
loadDashboard();