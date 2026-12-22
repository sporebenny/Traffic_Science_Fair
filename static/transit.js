

// ========================================
// Traffic Science Fair
// Mission 15 - Public Transport Frontend
// ========================================

const arrivalTimeInput = document.getElementById("arrivalTime");
const transitSearchButton = document.getElementById("transitSearchButton");
const transitStatus = document.getElementById("transitStatus");
const transitResults = document.getElementById("transitResults");


// ========================================
// 查詢大眾運輸方案
// ========================================

async function loadTransitResults() {

    const arrivalTime = arrivalTimeInput.value;

    if (!arrivalTime) {
        transitStatus.textContent = "請先選擇抵達起點時間。";
        return;
    }

    // HTML time input 格式：HH:mm
    const queryTime = `${arrivalTime}:00`;

    transitSearchButton.disabled = true;
    transitStatus.textContent = "正在查詢大眾運輸方案...";
    transitResults.replaceChildren();

    try {

        const response = await fetch(
            `/api/transit?arrival_time=${encodeURIComponent(queryTime)}`
        );

        if (!response.ok) {
            throw new Error(`API 錯誤：${response.status}`);
        }

        const data = await response.json();

        if (!Array.isArray(data.results) || data.results.length === 0) {
            throw new Error("API 沒有回傳可用的旅行方案。");
        }

        // ========================================
        // 依總旅行時間排序
        // ========================================

        const results = [...data.results].sort(
            (a, b) => a.total_minutes - b.total_minutes
        );

        transitStatus.textContent =
            `使用者預計抵達起點時間：${arrivalTime}。` +
            `查詢完成：${data.origin} → ${data.destination}，` +
            `共取得 ${results.length} 組情境。`;

        renderTransitResults(results, results[0].assumptions);
        

    } catch (error) {

        console.error("Transit API error:", error);

        transitStatus.textContent =
            `查詢失敗：${error.message}`;

    } finally {

        transitSearchButton.disabled = false;

    }
}


// ========================================
// 顯示查詢結果
// ========================================

function renderTransitResults(results, assumptions) {

    transitResults.replaceChildren();

    const heading = document.createElement("h3");
    heading.textContent = "大眾運輸方案比較";
    transitResults.appendChild(heading);

    // ========================================
    // 結果表格
    // ========================================

    const table = document.createElement("table");

    const thead = document.createElement("thead");
    const headerRow = document.createElement("tr");

    [
        "情境編號",
        "總旅行時間",
        "臺鐵出發",
        "最終抵達"
    ].forEach(label => {

        const th = document.createElement("th");
        th.textContent = label;
        headerRow.appendChild(th);

    });


    thead.appendChild(headerRow);
    table.appendChild(thead);

    // 建立表格內容
    const tbody = document.createElement("tbody");

results.forEach((result, index) => {

    const row = document.createElement("tr");

    const values = [
        result.scenario_id,
        `${result.total_minutes} 分鐘`,
        result.first_vehicle_departure_time,
        result.arrival_time
    ];

    values.forEach(value => {

        const td = document.createElement("td");
        td.textContent = value ?? "資料缺失";

        row.appendChild(td);

    });

    tbody.appendChild(row);

});

    table.appendChild(tbody);
    transitResults.appendChild(table);



    
    // ========================================
    // 各情境旅行階段明細
    // ========================================

    const detailHeading = document.createElement("h3");
    detailHeading.textContent = "旅行階段時間明細";
    transitResults.appendChild(detailHeading);

    results.forEach((result, index) => {



        const details = document.createElement("details");

        if (index === 0) {
            details.open = true;
        }

        const summary = document.createElement("summary");

        summary.textContent =
            `${result.scenario_id}｜總時間 ${result.total_minutes} 分鐘`;

        details.appendChild(summary);

        const stageTable = document.createElement("table");
        const stageBody = document.createElement("tbody");

        // 確認 stages 是否為有效陣列
        if (Array.isArray(result.stages) && result.stages.length > 0) {

            result.stages.forEach(stage => {

                const row = document.createElement("tr");

                const nameCell = document.createElement("td");
                nameCell.textContent = stage.name ?? "未知階段";

                const timeCell = document.createElement("td");
                timeCell.textContent =
                    `${stage.minutes ?? 0} 分鐘`;

                row.appendChild(nameCell);
                row.appendChild(timeCell);

                stageBody.appendChild(row);

            });

        } else {

            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 2;
            cell.textContent = "目前沒有取得旅行階段資料";

            row.appendChild(cell);
            stageBody.appendChild(row);

        }


        stageTable.appendChild(stageBody);
        details.appendChild(stageTable);

        transitResults.appendChild(details);

    }); // 結束 results.forEach()

    // ========================================
    // 模型假設與資料限制
    // ========================================

    const assumptionHeading = document.createElement("h3");
    assumptionHeading.textContent = "模型假設與資料限制";
    transitResults.appendChild(assumptionHeading);

    const assumptionList = document.createElement("ul");

    if (Array.isArray(assumptions) && assumptions.length > 0) {

        assumptions.forEach(item => {

            const li = document.createElement("li");
            li.textContent = item;
            assumptionList.appendChild(li);

        });

    } else {

        const li = document.createElement("li");
        li.textContent = "目前沒有取得模型假設資料。";
        assumptionList.appendChild(li);

    }

    transitResults.appendChild(assumptionList);

} // 結束 renderTransitResults()


// ========================================
// 查詢按鈕事件
// ========================================

transitSearchButton.addEventListener(
    "click",
    loadTransitResults
);



