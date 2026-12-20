const TABLE_HEADERS = {
  Customers: ["customer_id", "name"],
  Operators: ["operator_id", "name"],
  Parts: ["name", "customer_part_number", "revision", "modern_part_number", "default_quantity"],
  Entries: [
    "id", "timestamp", "machine", "operator_id", "operation_number", "quality",
    "quantity", "customer_name", "customer_part_number", "part_revision_number",
    "part_name", "modern_part_number", "job_number", "extra_info", "customer_id"
  ]
};

function doPost(e) {
  try {
    const request = JSON.parse(e && e.postData && e.postData.contents || "{}");
    const properties = PropertiesService.getScriptProperties();
    const expectedToken = properties.getProperty("SHARED_TOKEN");
    const spreadsheetId = properties.getProperty("SHEET_ID");
    if (!expectedToken || !spreadsheetId) {
      throw new Error("Set SHEET_ID and SHARED_TOKEN in Apps Script Properties.");
    }
    if (String(request.token || "") !== expectedToken) {
      throw new Error("Invalid shared token.");
    }

    const spreadsheet = SpreadsheetApp.openById(spreadsheetId);
    ensureTables(spreadsheet);
    const action = String(request.action || "");
    let result;
    if (action === "ping") {
      result = { ok: true };
    } else if (action === "pull_catalogs") {
      result = { ok: true, catalogs: readCatalogs(spreadsheet) };
    } else if (action === "sync_catalogs") {
      writeCatalogs(spreadsheet, request.catalogs || {});
      result = { ok: true };
    } else if (action === "append") {
      if (request.catalogs) writeCatalogs(spreadsheet, request.catalogs);
      appendEntry(spreadsheet, request.entry || {});
      result = { ok: true };
    } else if (action === "update_entry") {
      upsertEntry(spreadsheet, request.entry || {});
      result = { ok: true };
    } else if (action === "delete_entry") {
      deleteEntry(spreadsheet, request.entry_id);
      result = { ok: true };
    } else {
      throw new Error("Unsupported action: " + action);
    }
    return jsonResponse(result);
  } catch (error) {
    return jsonResponse({ ok: false, error: error && error.message ? error.message : String(error) });
  }
}

function jsonResponse(value) {
  return ContentService.createTextOutput(JSON.stringify(value))
    .setMimeType(ContentService.MimeType.JSON);
}

function ensureTables(spreadsheet) {
  Object.keys(TABLE_HEADERS).forEach(function (name) {
    let sheet = spreadsheet.getSheetByName(name);
    if (!sheet) sheet = spreadsheet.insertSheet(name);
    const firstRow = sheet.getRange(1, 1, 1, TABLE_HEADERS[name].length).getValues()[0];
    const hasHeader = firstRow.some(function (cell) { return String(cell).trim() !== ""; });
    if (!hasHeader) {
      sheet.getRange(1, 1, 1, TABLE_HEADERS[name].length).setValues([TABLE_HEADERS[name]]);
      sheet.setFrozenRows(1);
    }
    if (name === "Parts") sheet.getRange(1, 2, sheet.getMaxRows(), 1).setNumberFormat("@");
    if (name === "Entries") sheet.getRange(1, 9, sheet.getMaxRows(), 1).setNumberFormat("@");
  });
}

function readTable(spreadsheet, name) {
  const sheet = spreadsheet.getSheetByName(name);
  const values = sheet.getDataRange().getValues();
  if (values.length < 2) return [];
  const headers = values[0].map(function (value) { return String(value); });
  return values.slice(1).filter(function (row) {
    return row.some(function (cell) { return cell !== "" && cell !== null; });
  }).map(function (row) {
    const item = {};
    headers.forEach(function (header, index) {
      if (header) item[header] = row[index] === null ? "" : row[index];
    });
    return item;
  });
}

function readCatalogs(spreadsheet) {
  return {
    customers: readTable(spreadsheet, "Customers"),
    operators: readTable(spreadsheet, "Operators"),
    parts: readTable(spreadsheet, "Parts")
  };
}

function writeTable(spreadsheet, name, rows) {
  const sheet = spreadsheet.getSheetByName(name);
  const headers = TABLE_HEADERS[name];
  sheet.clearContents();
  sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
  sheet.setFrozenRows(1);
  if (!rows || !rows.length) return;
  const values = rows.map(function (item) {
    return headers.map(function (header) {
      const value = item[header];
      return value === null || value === undefined ? "" : value;
    });
  });
  sheet.getRange(2, 1, values.length, headers.length).setValues(values);
}

function writeCatalogs(spreadsheet, catalogs) {
  writeTable(spreadsheet, "Customers", catalogs.customers || []);
  writeTable(spreadsheet, "Operators", catalogs.operators || []);
  writeTable(spreadsheet, "Parts", catalogs.parts || []);
}

function entryRow(entry) {
  return TABLE_HEADERS.Entries.map(function (header) {
    const value = entry[header];
    return value === null || value === undefined ? "" : value;
  });
}

function appendEntry(spreadsheet, entry) {
  const sheet = spreadsheet.getSheetByName("Entries");
  sheet.appendRow(entryRow(entry));
}

function deleteEntry(spreadsheet, entryId) {
  if (!entryId) throw new Error("Entry ID is required for deletion.");
  const sheet = spreadsheet.getSheetByName("Entries");
  const lastRow = sheet.getLastRow();
  if (lastRow < 2) return;
  const ids = sheet.getRange(2, 1, lastRow - 1, 1).getValues();
  const offset = ids.findIndex(function (row) { return String(row[0]) === String(entryId); });
  if (offset >= 0) sheet.deleteRow(offset + 2);
}

function upsertEntry(spreadsheet, entry) {
  if (!entry.id) throw new Error("Entry ID is required for an update.");
  const sheet = spreadsheet.getSheetByName("Entries");
  const lastRow = sheet.getLastRow();
  if (lastRow < 2) {
    appendEntry(spreadsheet, entry);
    return;
  }
  const ids = sheet.getRange(2, 1, lastRow - 1, 1).getValues();
  const offset = ids.findIndex(function (row) { return String(row[0]) === String(entry.id); });
  if (offset < 0) {
    appendEntry(spreadsheet, entry);
  } else {
    sheet.getRange(offset + 2, 1, 1, TABLE_HEADERS.Entries.length).setValues([entryRow(entry)]);
  }
}
