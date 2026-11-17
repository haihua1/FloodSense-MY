import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const templatePath = "/Users/macbook/Downloads/onlinegantt_import_ready.xlsx";
const schedulePath = "/Users/macbook/Downloads/FloodSense_MY_FYP_Gantt_Chart.xlsx";
const outputDir = "/Users/macbook/Downloads/flood_100k_builder_pack/outputs/01a03eb2-17d3-7460-bbb8-dc2f6a75758e";
const outputPath = `${outputDir}/FloodSense_MY_OnlineGantt_Import.xlsx`;
const csvPath = `${outputDir}/FloodSense_MY_OnlineGantt_Import.csv`;
const previewPath = `${outputDir}/FloodSense_MY_OnlineGantt_Import_Preview.png`;

await fs.mkdir(outputDir, { recursive: true });
if (process.argv[2] === "preview-template") {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(templatePath));
  const preview = await workbook.render({ sheetName: "Gantt Chart", range: "A1:AJ37", scale: 1, format: "png" });
  await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));
  console.log((await workbook.inspect({ kind: "region", sheetId: "Gantt Chart", range: "A1:F8", maxChars: 3000 })).ndjson);
  console.log(previewPath);
  process.exit(0);
}

const schedule = await SpreadsheetFile.importXlsx(await FileBlob.load(schedulePath));
const scheduleSheet = schedule.worksheets.getItem("Schedule Data");
const sourceRows = scheduleSheet.getRange("A2:C36").values;
if (sourceRows.length !== 35 || sourceRows.some((row) => !row[0] || row[1] == null || row[2] == null)) {
  throw new Error("Expected 35 complete task rows in Schedule Data!A2:C36");
}

if (process.argv[2] === "csv") {
  const isoDate = (value) => {
    if (value instanceof Date) return value.toISOString().slice(0, 10);
    return new Date(Date.UTC(1899, 11, 30) + Number(value) * 86400000).toISOString().slice(0, 10);
  };
  const escapeCsv = (value) => {
    const text = String(value);
    return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
  };
  const rows = [["Task", "Start", "End"], ...sourceRows.map(([task, start, end]) => [task, isoDate(start), isoDate(end)])];
  const csvText = `${rows.map((row) => row.map(escapeCsv).join(",")).join("\r\n")}\r\n`;
  const csvWorkbook = await Workbook.fromCSV(csvText, { sheetName: "Gantt Chart" });
  const csvSheet = csvWorkbook.worksheets.getItem("Gantt Chart");
  csvSheet.getRange("A1:A36").format.columnWidth = 58;
  csvSheet.getRange("B1:C36").format.columnWidth = 15;
  console.log((await csvWorkbook.inspect({ kind: "region", sheetId: "Gantt Chart", range: "A1:C36", maxChars: 3500 })).ndjson);
  const preview = await csvWorkbook.render({ sheetName: "Gantt Chart", range: "A1:C36", scale: 1.2, format: "png" });
  await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));
  await fs.writeFile(csvPath, csvText, "utf8");
  console.log(csvPath);
  console.log(previewPath);
  process.exit(0);
}

const workbook = Workbook.create();
const sheet = workbook.worksheets.add("Gantt Chart");
sheet.getRange("A1:C1").values = [["Task", "Start", "End"]];
sheet.getRange("A2:C36").values = sourceRows;
sheet.getRange("B2:C36").format.numberFormat = "yyyy-mm-dd";
sheet.freezePanes.freezeRows(1);
sheet.showGridLines = false;
sheet.getRange("A1:C1").format = {
  fill: "#17365D",
  font: { bold: true, color: "#FFFFFF" },
  borders: { preset: "all", style: "thin", color: "#17365D" },
};
sheet.getRange("A2:C36").format.borders = { preset: "all", style: "thin", color: "#D9E2F3" };
sheet.getRange("A1:A36").format.columnWidth = 58;
sheet.getRange("B1:C36").format.columnWidth = 15;
sheet.getRange("A1:C36").format.rowHeight = 20;
for (let row = 2; row <= 36; row += 1) {
  const task = String(sourceRows[row - 2][0]);
  if (task.startsWith("CHAPTER ") || task.startsWith("PART ")) {
    sheet.getRange(`A${row}:C${row}`).format = {
      fill: "#EAF0F7",
      font: { bold: true, color: "#17365D" },
      borders: { preset: "all", style: "thin", color: "#C7D3E3" },
    };
    sheet.getRange(`B${row}:C${row}`).format.numberFormat = "yyyy-mm-dd";
  }
}

console.log((await workbook.inspect({ kind: "region", sheetId: "Gantt Chart", range: "A1:E8", maxChars: 3000 })).ndjson);
console.log((await workbook.inspect({ kind: "region", sheetId: "Gantt Chart", range: "A30:C36", maxChars: 3000 })).ndjson);
console.log((await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
})).ndjson);

const preview = await workbook.render({ sheetName: "Gantt Chart", range: "A1:C36", scale: 1.5, format: "png" });
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log(outputPath);
console.log(previewPath);
