/* ═══════════════════════════════════════
   华纳文化 · 内容生成平台 — 前端逻辑

   核心函数一共 8 个：
   createProject()          创建项目
   confirmSelectTopic()     确认选择选题
   reviewCopy(approved)     审核文案
   reviewImages(approved)   审核图片
   loadProject(id)          加载已有项目
   listProjects()           查看历史项目
   renderStep(data)         渲染当前步骤
   copyToClipboard()        复制文案
   ═══════════════════════════════════════ */

// ── 配置 ──
const API_BASE = "http://localhost:8000/api";

// ── 全局状态 ──
let currentProjectId = null;
let currentData = null;       // 当前工作流状态
let selectedTopicIndex = -1;  // 前端临时记录：选了哪个选题

// ═══════════════════════════════════════════════
//  1. 创建项目
// ═══════════════════════════════════════════════

async function createProject() {
    const text = document.getElementById("inputText").value.trim();
    if (!text) {
        showToast("请输入活动信息");
        return;
    }

    showLoading("AI 正在生成 5 个选题...");

    try {
        const resp = await fetch(`${API_BASE}/projects`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ input_text: text }),
        });

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || "创建失败");
        }

        const data = await resp.json();
        currentProjectId = data.project_id;
        currentData = data;
        selectedTopicIndex = -1;
        renderStep(data);

    } catch (e) {
        showToast("创建失败: " + e.message);
        hideLoading();
    }
}


// ═══════════════════════════════════════════════
//  2. 选择选题
// ═══════════════════════════════════════════════

function onTopicCardClick(index) {
    selectedTopicIndex = index;
    // 更新选中样式
    document.querySelectorAll(".topic-card").forEach((card, i) => {
        card.classList.toggle("selected", i === index);
    });
    document.getElementById("btnSelectTopic").disabled = false;
}

async function confirmSelectTopic() {
    if (selectedTopicIndex < 0) {
        showToast("请先选择一个选题");
        return;
    }

    showLoading("AI 正在生成文案...");

    try {
        const resp = await fetch(`${API_BASE}/projects/${currentProjectId}/select-topic`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ topic_index: selectedTopicIndex }),
        });

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || "选择失败");
        }

        const data = await resp.json();
        currentData = data;
        renderStep(data);

    } catch (e) {
        showToast("选择失败: " + e.message);
        hideLoading();
    }
}


// ═══════════════════════════════════════════════
//  3. 审核文案
// ═══════════════════════════════════════════════

async function reviewCopy(approved) {
    if (approved) {
        showLoading("AI 正在生成配图...");
    } else {
        showLoading("AI 正在重新生成文案...");
    }

    try {
        const resp = await fetch(`${API_BASE}/projects/${currentProjectId}/review-copy`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ approved: approved }),
        });

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || "审核失败");
        }

        const data = await resp.json();
        currentData = data;
        renderStep(data);

    } catch (e) {
        showToast("审核失败: " + e.message);
        hideLoading();
    }
}


// ═══════════════════════════════════════════════
//  4. 审核图片
// ═══════════════════════════════════════════════

async function reviewImages(approved) {
    if (approved) {
        showLoading("正在导出...");
    } else {
        showLoading("AI 正在重新生成图片...");
    }

    try {
        const resp = await fetch(`${API_BASE}/projects/${currentProjectId}/review-images`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ approved: approved }),
        });

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || "审核失败");
        }

        const data = await resp.json();
        currentData = data;
        renderStep(data);

    } catch (e) {
        showToast("审核失败: " + e.message);
        hideLoading();
    }
}


// ═══════════════════════════════════════════════
//  5. 加载已有项目
// ═══════════════════════════════════════════════

async function loadProject(id) {
    showLoading("加载项目中...");

    try {
        const resp = await fetch(`${API_BASE}/projects/${id}`);
        if (!resp.ok) throw new Error("加载失败");

        const data = await resp.json();
        currentProjectId = id;
        currentData = data;
        renderStep(data);

    } catch (e) {
        showToast("加载失败: " + e.message);
        hideLoading();
    }
}


// ═══════════════════════════════════════════════
//  6. 查看历史项目
// ═══════════════════════════════════════════════

async function listProjects() {
    try {
        const resp = await fetch(`${API_BASE}/projects`);
        if (!resp.ok) throw new Error("加载失败");

        const projects = await resp.json();
        const container = document.getElementById("historyList");
        container.innerHTML = "";

        if (projects.length === 0) {
            container.innerHTML = '<p style="color:var(--text-muted)">暂无历史项目</p>';
            return;
        }

        projects.forEach(p => {
            const item = document.createElement("div");
            item.className = "history-item";
            item.onclick = () => loadProject(p.id);
            item.innerHTML = `
                <span class="history-text">#${p.id} ${p.input_text}</span>
                <span class="history-status ${p.status}">
                    ${p.status === "completed" ? "已完成" : "进行中"}
                </span>
            `;
            container.appendChild(item);
        });

    } catch (e) {
        showToast("加载历史失败: " + e.message);
    }
}


// ═══════════════════════════════════════════════
//  7. 渲染当前步骤（核心 UI 逻辑）
// ═══════════════════════════════════════════════

function renderStep(data) {
    hideLoading();
    hideAllPanels();

    const step = data.current_step;

    // 更新步骤指示器
    updateStepsBar(step);

    switch (step) {
        case "selecting_topic":
            renderTopics(data);
            break;

        case "generating_copy":
            // 还在生成中，保持 loading
            showLoading("AI 正在生成文案...");
            break;

        case "reviewing_copy":
            renderCopyReview(data);
            break;

        case "reviewing_images":
            renderImageReview(data);
            break;

        case "completed":
            renderExport(data);
            break;

        default:
            showToast("未知状态: " + step);
            showNewProject();
    }
}

function renderTopics(data) {
    const panel = document.getElementById("panelTopic");
    const list = document.getElementById("topicList");
    list.innerHTML = "";

    (data.topics || []).forEach((topic, i) => {
        const card = document.createElement("div");
        card.className = "topic-card";
        card.onclick = () => onTopicCardClick(i);
        card.innerHTML = `
            <span class="topic-index">${i + 1}</span>
            <div class="topic-title">${escapeHtml(topic.title)}</div>
            <div class="topic-desc">${escapeHtml(topic.description)}</div>
        `;
        list.appendChild(card);
    });

    document.getElementById("btnSelectTopic").disabled = true;
    panel.style.display = "block";
}

function renderCopyReview(data) {
    const panel = document.getElementById("panelCopy");
    document.getElementById("copyVersionLabel").textContent = `第 ${data.copy_version} 版`;
    document.getElementById("copyContent").textContent = data.copy_content;
    panel.style.display = "block";
}

function renderImageReview(data) {
    const panel = document.getElementById("panelImage");
    const grid = document.getElementById("imageList");
    grid.innerHTML = "";

    (data.images || []).forEach((img, i) => {
        const card = document.createElement("div");
        card.className = "image-card";

        // 判断是真实图片还是占位文件
        const isRealImage = img.path && (img.path.endsWith(".png") || img.path.endsWith(".jpg"));

        card.innerHTML = isRealImage
            ? `<img src="${API_BASE}/${img.path}" alt="图片${i + 1}">`
            : `<div class="image-placeholder">图片 ${i + 1}<br><small>（接入图片API后显示）</small></div>`;

        card.innerHTML += `<div class="image-prompt">${escapeHtml(img.prompt || "")}</div>`;
        grid.appendChild(card);
    });

    panel.style.display = "block";
}

function renderExport(data) {
    const panel = document.getElementById("panelDone");

    // 公众号文案
    document.getElementById("exportCopy").textContent = data.copy_content || "";

    // 小红书图片
    const grid = document.getElementById("exportImages");
    grid.innerHTML = "";

    (data.images || []).forEach((img, i) => {
        const card = document.createElement("div");
        card.className = "image-card";
        const isRealImage = img.path && (img.path.endsWith(".png") || img.path.endsWith(".jpg"));

        card.innerHTML = isRealImage
            ? `<img src="${API_BASE}/${img.path}" alt="图片${i + 1}">`
            : `<div class="image-placeholder">图片 ${i + 1}</div>`;
        grid.appendChild(card);
    });

    panel.style.display = "block";
}


// ═══════════════════════════════════════════════
//  8. 复制文案到剪贴板
// ═══════════════════════════════════════════════

function copyToClipboard() {
    const text = currentData?.copy_content || "";
    if (!text) {
        showToast("没有可复制的文案");
        return;
    }

    navigator.clipboard.writeText(text).then(() => {
        showToast("文案已复制到剪贴板");
    }).catch(() => {
        // 降级方案
        const ta = document.createElement("textarea");
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
        showToast("文案已复制到剪贴板");
    });
}


// ═══════════════════════════════════════════════
//  UI 辅助函数
// ═══════════════════════════════════════════════

function showNewProject() {
    currentProjectId = null;
    currentData = null;
    selectedTopicIndex = -1;
    hideAllPanels();
    updateStepsBar("input");
    document.getElementById("panelInput").style.display = "block";
    document.getElementById("inputText").value = "";
}

function showLoading(text) {
    hideAllPanels();
    document.getElementById("loadingText").textContent = text || "AI 正在工作中...";
    document.getElementById("panelLoading").style.display = "block";
}

function hideLoading() {
    document.getElementById("panelLoading").style.display = "none";
}

function hideAllPanels() {
    document.querySelectorAll(".panel").forEach(p => p.style.display = "none");
}

function updateStepsBar(currentStep) {
    const stepMap = {
        "input":              ["input"],
        "selecting_topic":    ["input", "topic"],
        "generating_copy":    ["input", "topic", "copy"],
        "reviewing_copy":     ["input", "topic", "copy"],
        "copy_decided":       ["input", "topic", "copy"],
        "reviewing_images":   ["input", "topic", "copy", "image"],
        "images_decided":     ["input", "topic", "copy", "image"],
        "completed":          ["input", "topic", "copy", "image", "done"],
    };

    const activeSteps = stepMap[currentStep] || ["input"];

    document.querySelectorAll(".step").forEach(el => {
        const name = el.dataset.step;
        el.classList.remove("active", "done");

        if (name === activeSteps[activeSteps.length - 1]) {
            el.classList.add("active");
        } else if (activeSteps.includes(name)) {
            el.classList.add("done");
        }
    });
}

function showToast(message) {
    // 移除旧 toast
    document.querySelectorAll(".toast").forEach(t => t.remove());
    
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    document.body.appendChild(toast);
    
    // 2秒后自动移除
    setTimeout(() => toast.remove(), 2000);
}

function escapeHtml(str) {
    return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// ═══════════════════════════════════════════════
//  页面初始化
// ═══════════════════════════════════════════════

window.onload = function() {
    showNewProject();
    // 加载历史项目
    listProjects();
};
