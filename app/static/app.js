"use strict";

const API = "/api/v1";
const $ = (id) => document.getElementById(id);

const state = {
  token: localStorage.getItem("token"),
  currency: localStorage.getItem("currency") || "₹",
  month: currentMonth(),
  expenses: [],
  categories: [],
  summary: null,
  editingId: null,
  registerMode: false,
};

/* ---------- helpers ---------- */

function pad(n) { return String(n).padStart(2, "0"); }

function toDateStr(d) { return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; }

function currentMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
}

function shiftMonth(month, delta) {
  const [y, m] = month.split("-").map(Number);
  const d = new Date(y, m - 1 + delta, 1);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
}

function monthLabel(month) {
  const [y, m] = month.split("-").map(Number);
  return new Date(y, m - 1, 1).toLocaleDateString(undefined, { month: "long", year: "numeric" });
}

function dayLabel(dateStr) {
  const today = toDateStr(new Date());
  const yesterday = toDateStr(new Date(Date.now() - 86400000));
  if (dateStr === today) return "Today";
  if (dateStr === yesterday) return "Yesterday";
  const [y, m, d] = dateStr.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
}

function money(minor) {
  const value = (minor / 100).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return `${state.currency}${value}`;
}

function esc(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 2200);
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  const res = await fetch(API + path, { ...options, headers });

  if (res.status === 401 && state.token) {
    logout();
    throw new Error("Your session expired. Please sign in again.");
  }
  if (res.status === 204) return null;

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    let msg = data.detail;
    if (Array.isArray(msg)) msg = msg.map((e) => e.msg).join(", ");
    throw new Error(msg || "Something went wrong");
  }
  return data;
}

/* ---------- auth ---------- */

function showAuth() {
  $("app-view").classList.add("hidden");
  $("auth-view").classList.remove("hidden");
}

function showApp() {
  $("auth-view").classList.add("hidden");
  $("app-view").classList.remove("hidden");
  refresh();
}

function logout() {
  state.token = null;
  localStorage.removeItem("token");
  showAuth();
}

function setAuthMode(register) {
  state.registerMode = register;
  $("auth-subtitle").textContent = register ? "Create your account" : "Sign in to see your expenses";
  $("auth-submit").textContent = register ? "Create account" : "Sign in";
  $("auth-switch-text").textContent = register ? "Already have an account?" : "New here?";
  $("auth-switch").textContent = register ? "Sign in" : "Create an account";
  $("auth-password").autocomplete = register ? "new-password" : "current-password";
  $("auth-error").textContent = "";
}

$("auth-switch").addEventListener("click", (e) => {
  e.preventDefault();
  setAuthMode(!state.registerMode);
});

$("auth-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("auth-error").textContent = "";
  const path = state.registerMode ? "/auth/register" : "/auth/login";
  try {
    const data = await api(path, {
      method: "POST",
      body: JSON.stringify({ email: $("auth-email").value.trim(), password: $("auth-password").value }),
    });
    state.token = data.access_token;
    localStorage.setItem("token", state.token);
    $("auth-password").value = "";
    showApp();
  } catch (err) {
    $("auth-error").textContent = err.message;
  }
});

$("logout").addEventListener("click", logout);

/* ---------- loading and rendering ---------- */

async function refresh() {
  try {
    const [expenses, summary, categories] = await Promise.all([
      api(`/expenses?month=${state.month}`),
      api(`/summary/monthly?month=${state.month}`),
      api("/categories"),
    ]);
    state.expenses = expenses;
    state.summary = summary;
    state.categories = categories;
    render();
  } catch (err) {
    toast(err.message);
  }
}

function categoryName(id) {
  const c = state.categories.find((c) => c.id === id);
  return c ? c.name : "Uncategorized";
}

function render() {
  const s = state.summary;
  $("month-label").textContent = monthLabel(state.month);
  $("next-month").disabled = state.month >= currentMonth();
  $("currency").value = state.currency;

  // Total and budget
  $("total").textContent = money(s.total);
  $("count").textContent = `${s.count} expense${s.count === 1 ? "" : "s"}`;
  const bar = $("progress-bar");
  if (s.budget) {
    const pct = Math.min(100, (s.total / s.budget) * 100);
    bar.style.width = `${pct}%`;
    bar.classList.toggle("over", s.remaining < 0);
    $("budget-text").textContent =
      s.remaining >= 0
        ? `${money(s.remaining)} left of ${money(s.budget)}`
        : `${money(-s.remaining)} over budget of ${money(s.budget)}`;
    $("edit-budget").textContent = "Change";
  } else {
    bar.style.width = "0";
    $("budget-text").textContent = "No budget set";
    $("edit-budget").textContent = "Set budget";
  }

  // Categories
  $("categories-card").classList.toggle("hidden", s.by_category.length === 0);
  $("categories").innerHTML = s.by_category
    .map((c) => {
      const pct = s.total ? (c.total / s.total) * 100 : 0;
      return `<div class="cat-row">
        <div class="cat-head"><span>${esc(c.category)}</span><strong>${money(c.total)}</strong></div>
        <div class="bar"><div style="width:${pct.toFixed(1)}%"></div></div>
      </div>`;
    })
    .join("");

  // Expenses grouped by day
  if (state.expenses.length === 0) {
    $("expenses").innerHTML = `<div class="empty">No expenses this month.<br>Tap + to add your first one.</div>`;
    return;
  }
  const dayTotals = Object.fromEntries(s.by_day.map((d) => [d.date, d.total]));
  let html = "";
  let lastDay = null;
  for (const e of state.expenses) {
    if (e.expense_date !== lastDay) {
      lastDay = e.expense_date;
      html += `<div class="day-head"><span>${esc(dayLabel(lastDay))}</span><span>${money(dayTotals[lastDay] || 0)}</span></div>`;
    }
    html += `<div class="expense" data-id="${e.id}">
      <div class="expense-main">
        <div class="expense-title">${esc(categoryName(e.category_id))}</div>
        ${e.description ? `<div class="expense-note">${esc(e.description)}</div>` : ""}
      </div>
      <div class="expense-amount">${money(e.amount)}</div>
    </div>`;
  }
  $("expenses").innerHTML = html;
}

$("expenses").addEventListener("click", (e) => {
  const row = e.target.closest(".expense");
  if (row) openExpenseDialog(Number(row.dataset.id));
});

$("prev-month").addEventListener("click", () => { state.month = shiftMonth(state.month, -1); refresh(); });
$("next-month").addEventListener("click", () => {
  if (state.month < currentMonth()) { state.month = shiftMonth(state.month, 1); refresh(); }
});

$("currency").addEventListener("change", (e) => {
  state.currency = e.target.value;
  localStorage.setItem("currency", state.currency);
  render();
});

/* ---------- expense dialog ---------- */

function fillCategorySelect(selectedId) {
  const options = [`<option value="">Uncategorized</option>`].concat(
    state.categories.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`)
  );
  $("f-category").innerHTML = options.join("");
  $("f-category").value = selectedId ? String(selectedId) : "";
}

function openExpenseDialog(id = null) {
  state.editingId = id;
  const expense = id ? state.expenses.find((e) => e.id === id) : null;
  $("expense-title").textContent = expense ? "Edit expense" : "Add expense";
  $("f-delete").classList.toggle("hidden", !expense);
  $("expense-error").textContent = "";
  $("f-amount").value = expense ? (expense.amount / 100).toFixed(2) : "";
  $("f-description").value = expense ? expense.description : "";
  $("f-new-category").value = "";
  fillCategorySelect(expense ? expense.category_id : null);

  // Default date: today, or the last day of the viewed month if it is a past month.
  let date = toDateStr(new Date());
  if (!expense && state.month !== currentMonth()) date = `${state.month}-01`;
  $("f-date").value = expense ? expense.expense_date : date;

  $("expense-dialog").showModal();
  if (!expense) $("f-amount").focus();
}

$("add-btn").addEventListener("click", () => openExpenseDialog());
$("f-cancel").addEventListener("click", () => $("expense-dialog").close());

$("expense-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("expense-error").textContent = "";
  const amount = Math.round(parseFloat($("f-amount").value) * 100);
  if (!Number.isFinite(amount) || amount <= 0) {
    $("expense-error").textContent = "Enter an amount greater than zero.";
    return;
  }
  try {
    let categoryId = $("f-category").value ? Number($("f-category").value) : null;
    const newName = $("f-new-category").value.trim();
    if (newName) {
      const existing = state.categories.find((c) => c.name.toLowerCase() === newName.toLowerCase());
      categoryId = existing ? existing.id : (await api("/categories", { method: "POST", body: JSON.stringify({ name: newName }) })).id;
    }
    const body = {
      amount,
      description: $("f-description").value.trim(),
      expense_date: $("f-date").value,
      category_id: categoryId,
    };
    const editing = state.editingId;
    await api(editing ? `/expenses/${editing}` : "/expenses", {
      method: editing ? "PUT" : "POST",
      body: JSON.stringify(body),
    });
    $("expense-dialog").close();
    // Jump to the month of the saved expense so the user sees it.
    state.month = body.expense_date.slice(0, 7);
    await refresh();
    toast(editing ? "Expense updated" : "Expense added");
  } catch (err) {
    $("expense-error").textContent = err.message;
  }
});

$("f-delete").addEventListener("click", async () => {
  if (!confirm("Delete this expense?")) return;
  try {
    await api(`/expenses/${state.editingId}`, { method: "DELETE" });
    $("expense-dialog").close();
    await refresh();
    toast("Expense deleted");
  } catch (err) {
    $("expense-error").textContent = err.message;
  }
});

/* ---------- budget dialog ---------- */

$("edit-budget").addEventListener("click", () => {
  $("budget-month").textContent = monthLabel(state.month);
  $("b-amount").value = state.summary.budget ? (state.summary.budget / 100).toFixed(2) : "";
  $("budget-error").textContent = "";
  $("budget-dialog").showModal();
  $("b-amount").focus();
});

$("b-cancel").addEventListener("click", () => $("budget-dialog").close());

$("budget-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const amount = Math.round(parseFloat($("b-amount").value) * 100);
  if (!Number.isFinite(amount) || amount <= 0) {
    $("budget-error").textContent = "Enter an amount greater than zero.";
    return;
  }
  try {
    await api(`/budgets/${state.month}`, { method: "PUT", body: JSON.stringify({ amount }) });
    $("budget-dialog").close();
    await refresh();
    toast("Budget saved");
  } catch (err) {
    $("budget-error").textContent = err.message;
  }
});

/* ---------- start ---------- */

setAuthMode(false);
if (state.token) showApp(); else showAuth();
