const form = document.querySelector("#queryForm");
const input = document.querySelector("#questionInput");
const resultArea = document.querySelector("#resultArea");
const processLine = document.querySelector("#processLine");
const sendButton = document.querySelector(".send-button");
const stepItems = Array.from(document.querySelectorAll("#steps li"));
const examples = Array.from(document.querySelectorAll(".example"));
const healthText = document.querySelector("#healthText");

const stageOrder = [
  "understanding",
  "generating_sql",
  "validating_sql",
  "repairing_sql",
  "querying_database",
  "rendering_result",
];

const stageLabels = {
  understanding: "理解问题",
  generating_sql: "生成 SQL",
  validating_sql: "校验 SQL",
  repairing_sql: "修复 SQL",
  querying_database: "查询数据库",
  rendering_result: "整理结果",
};

let latestSql = "";

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function renderValue(value) {
  if (value === null || value === undefined || value === "") {
    return '<span class="meta">空</span>';
  }
  if (typeof value === "object") {
    return escapeHtml(JSON.stringify(value));
  }
  return escapeHtml(value);
}

function resetSteps() {
  stepItems.forEach((item) => {
    item.classList.remove("active", "done");
  });
}

function setStage(stage, message) {
  const normalizedStage = stage === "repairing_sql" ? "validating_sql" : stage;
  const currentIndex = stageOrder.indexOf(stage);
  const visibleIndex = stageOrder.indexOf(normalizedStage);

  stepItems.forEach((item) => {
    const itemStage = item.dataset.stage;
    const itemIndex = stageOrder.indexOf(itemStage);
    item.classList.toggle("active", itemStage === normalizedStage);
    item.classList.toggle(
      "done",
      currentIndex > -1 && itemIndex > -1 && itemIndex < visibleIndex,
    );
  });

  processLine.innerHTML = `<strong>${escapeHtml(stageLabels[stage] || "处理中")}</strong> · ${escapeHtml(message)}`;
}

function renderPending() {
  resultArea.innerHTML = `
    <div class="pending">
      <div>
        <div class="spinner" aria-hidden="true"></div>
        <p>正在处理查询</p>
      </div>
    </div>
  `;
}

function renderSql(sql) {
  if (!sql) return "";
  return `
    <details class="sql-box">
      <summary>查看 SQL</summary>
      <pre><code>${escapeHtml(sql)}</code></pre>
    </details>
  `;
}

function renderDetail(row) {
  const entries = Object.entries(row);
  if (!entries.length) {
    return '<div class="empty-state"><p>没有返回字段。</p></div>';
  }
  return `
    <div class="detail-grid">
      ${entries
        .map(
          ([key, value]) => `
            <div class="detail-key">${escapeHtml(key)}</div>
            <div class="detail-value">${renderValue(value)}</div>
          `,
        )
        .join("")}
    </div>
  `;
}

function renderTable(rows) {
  if (!rows.length) {
    return '<div class="empty-state"><p>没有查询到匹配结果。</p></div>';
  }
  const columns = Object.keys(rows[0]);
  return `
    <div class="table-wrap">
      <table>
        <thead>
          <tr>${columns.map((column) => `<th>${escapeHtml(column)}</th>`).join("")}</tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (row) => `
                <tr>
                  ${columns.map((column) => `<td>${renderValue(row[column])}</td>`).join("")}
                </tr>
              `,
            )
            .join("")}
        </tbody>
      </table>
    </div>
  `;
}

function renderDone(payload) {
  const rows = payload.results || [];
  const resultBody = rows.length === 1 ? renderDetail(rows[0]) : renderTable(rows);
  const truncated = payload.truncated ? "，已截断" : "";
  const repaired = payload.retry_used ? "，已自动修复 SQL" : "";

  resultArea.innerHTML = `
    <div class="result-head">
      <div class="result-title">
        <h2>查询结果</h2>
        <p>返回 ${payload.row_count} 条${truncated}${repaired}</p>
      </div>
      <p class="meta">当前问题</p>
    </div>
    ${renderSql(payload.sql)}
    ${resultBody}
  `;
  processLine.innerHTML = "<strong>完成</strong> · 结果已整理";
  stepItems.forEach((item) => {
    item.classList.remove("active");
    item.classList.add("done");
  });
}

function renderError(event) {
  resultArea.innerHTML = `
    <div class="error-view">
      <h2>查询失败</h2>
      <p>${escapeHtml(event.message || "未知错误")}</p>
      <p>${escapeHtml(event.suggestion || "请修改问题后重新查询。")}</p>
      ${renderSql(event.sql || latestSql)}
    </div>
  `;
  processLine.innerHTML = "<strong>失败</strong> · 请调整问题后重试";
}

async function query(question) {
  latestSql = "";
  resetSteps();
  renderPending();
  sendButton.disabled = true;

  try {
    const response = await fetch("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    if (!response.ok || !response.body) {
      const message = await response.text();
      throw new Error(message || "请求失败");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (!line.trim()) continue;
        const event = JSON.parse(line);
        if (event.type === "stage") {
          setStage(event.stage, event.message);
        }
        if (event.type === "sql") {
          latestSql = event.sql || "";
        }
        if (event.type === "done") {
          renderDone(event.payload);
        }
        if (event.type === "error") {
          renderError(event);
        }
      }
    }
  } catch (error) {
    renderError({
      message: error.message,
      suggestion: "确认后端服务正在运行，或稍后重试。",
    });
  } finally {
    sendButton.disabled = false;
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (!question) return;
  query(question);
});

examples.forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.textContent.trim();
    input.focus();
  });
});

fetch("/api/health")
  .then((response) => {
    if (!response.ok) {
      throw new Error("healthcheck failed");
    }
    return response.json();
  })
  .then((data) => {
    healthText.textContent = `${data.kimi_model} / ${data.table_count} 张表 / ${data.field_metadata_count} 个字段名`;
  })
  .catch(() => {
    healthText.textContent = "本机服务未就绪";
  });
