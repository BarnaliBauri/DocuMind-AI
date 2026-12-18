
function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();

  window.setTimeout(() => {
    URL.revokeObjectURL(url);
  }, 1000);
}

function safeFilename(filename: string): string {
  return filename
    .replace(/[<>:"/\\|?*\x00-\x1F]/g, "_")
    .replace(/\s+/g, "_")
    .replace(/^\.+/, "")
    .slice(0, 150) || "export";
}

export function exportJSON(
  data: unknown,
  filename: string
): void {
  const blob = new Blob(
    [JSON.stringify(data, null, 2)],
    { type: "application/json;charset=utf-8" }
  );

  downloadBlob(blob, `${safeFilename(filename)}.json`);
}

function escapeCSVValue(value: unknown): string {
  let text = value == null ? "" : String(value);

  if (/^[\s]*[=+\-@]/.test(text)) {
    text = `'${text}`;
  }

  return `"${text.replace(/"/g, '""')}"`;
}

export function exportCSV(
  headers: string[],
  rows: unknown[][],
  filename: string
): void {
  const csv = [
    headers.map(escapeCSVValue).join(","),
    ...rows.map(row => row.map(escapeCSVValue).join(","))
  ].join("\r\n");

  const blob = new Blob(
    ["\uFEFF", csv],
    { type: "text/csv;charset=utf-8" }
  );

  downloadBlob(blob, `${safeFilename(filename)}.csv`);
}

export function exportMarkdown(
  markdown: string,
  filename: string
): void {
  const blob = new Blob(
    [markdown],
    { type: "text/markdown;charset=utf-8" }
  );

  downloadBlob(blob, `${safeFilename(filename)}.md`);
}

function escapeHTML(value: string): string {
  return value.replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[character] ?? character);
}

function renderInlineMarkdown(value: string): string {
  let html = escapeHTML(value);

  // Inline code
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");

  // Bold and italic
  html = html.replace(
    /\*\*(.+?)\*\*/g,
    "<strong>$1</strong>"
  );
  html = html.replace(
    /__(.+?)__/g,
    "<strong>$1</strong>"
  );
  html = html.replace(
    /(?<!\*)\*([^*\n]+)\*(?!\*)/g,
    "<em>$1</em>"
  );
  html = html.replace(
    /(?<!_)_([^_\n]+)_(?!_)/g,
    "<em>$1</em>"
  );

  return html;
}

function renderMarkdown(content: string): string {
  const lines = content.replace(/\r\n/g, "\n").split("\n");

  const output: string[] = [];
  let paragraph: string[] = [];
  let listType: "ul" | "ol" | null = null;
  let blockquote: string[] = [];
  let tableRows: string[][] = [];

  const flushParagraph = () => {
    if (paragraph.length) {
      output.push(
        `<p>${paragraph.map(renderInlineMarkdown).join("<br />")}</p>`
      );
      paragraph = [];
    }
  };

  const closeList = () => {
    if (listType) {
      output.push(`</${listType}>`);
      listType = null;
    }
  };

  const flushBlockquote = () => {
    if (blockquote.length) {
      output.push(
        `<blockquote>${blockquote
          .map(renderInlineMarkdown)
          .join("<br />")}</blockquote>`
      );
      blockquote = [];
    }
  };

  const flushTable = () => {
    if (!tableRows.length) return;

    const rows = tableRows.filter(
      row => !row.every(cell => /^:?-{3,}:?$/.test(cell.trim()))
    );

    if (rows.length) {
      const [header, ...body] = rows;

      output.push("<table><thead><tr>");
      header.forEach(cell => {
        output.push(`<th>${renderInlineMarkdown(cell.trim())}</th>`);
      });
      output.push("</tr></thead>");

      if (body.length) {
        output.push("<tbody>");
        body.forEach(row => {
          output.push("<tr>");
          row.forEach(cell => {
            output.push(`<td>${renderInlineMarkdown(cell.trim())}</td>`);
          });
          output.push("</tr>");
        });
        output.push("</tbody>");
      }

      output.push("</table>");
    }

    tableRows = [];
  };

  const flushAll = () => {
    flushParagraph();
    closeList();
    flushBlockquote();
    flushTable();
  };

  for (let index = 0; index < lines.length; index++) {
    const line = lines[index];
    const trimmed = line.trim();

    if (!trimmed) {
      flushAll();
      continue;
    }

    if (trimmed.startsWith("|") && trimmed.endsWith("|")) {
      flushParagraph();
      closeList();
      flushBlockquote();

      tableRows.push(
        trimmed.slice(1, -1).split("|")
      );
      continue;
    }

    flushTable();

    if (/^```/.test(trimmed)) {
      flushAll();

      const codeLines: string[] = [];
      index++;

      while (index < lines.length && !/^```/.test(lines[index].trim())) {
        codeLines.push(lines[index]);
        index++;
      }

      output.push(
        `<pre><code>${escapeHTML(codeLines.join("\n"))}</code></pre>`
      );
      continue;
    }

    const heading = trimmed.match(/^(#{1,6})\s+(.+)$/);

    if (heading) {
      flushAll();
      const level = heading[1].length;
      output.push(
        `<h${level}>${renderInlineMarkdown(heading[2])}</h${level}>`
      );
      continue;
    }

    if (/^([-*_])(?:\s*\1){2,}$/.test(trimmed)) {
      flushAll();
      output.push("<hr />");
      continue;
    }

    if (trimmed.startsWith(">")) {
      flushParagraph();
      closeList();

      blockquote.push(trimmed.replace(/^>\s?/, ""));
      continue;
    }

    flushBlockquote();

    const unordered = trimmed.match(/^[-*+]\s+(.+)$/);
    const ordered = trimmed.match(/^\d+[.)]\s+(.+)$/);

    if (unordered || ordered) {
      flushParagraph();

      const nextType = unordered ? "ul" : "ol";

      if (listType !== nextType) {
        closeList();
        listType = nextType;
        output.push(`<${listType}>`);
      }

      output.push(
        `<li>${renderInlineMarkdown((unordered ?? ordered)![1])}</li>`
      );
      continue;
    }

    closeList();
    paragraph.push(trimmed);
  }

  flushAll();

  return output.join("\n");
}

export function exportPDF(
  title: string,
  content: string
): void {
  const printWindow = window.open("", "_blank");

  if (!printWindow) {
    throw new Error(
      "The print window was blocked. Allow pop-ups and try again."
    );
  }

  const escapedTitle = escapeHTML(title);
  const renderedContent = renderMarkdown(content);

  printWindow.document.open();
  printWindow.document.write(`
    <!DOCTYPE html>
    <html lang="en">
      <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>${escapedTitle}</title>

        <style>
          * {
            box-sizing: border-box;
          }

          body {
            font-family: Arial, Helvetica, sans-serif;
            max-width: 850px;
            margin: 48px auto;
            padding: 0 36px;
            color: #243044;
            font-size: 11pt;
            line-height: 1.75;
          }

          h1 {
            font-size: 25pt;
            line-height: 1.25;
            color: #172554;
            padding-bottom: 16px;
            margin-bottom: 28px;
            border-bottom: 2px solid #dbe4f0;
          }

          h2 {
            margin-top: 30px;
            margin-bottom: 12px;
            font-size: 17pt;
            color: #1e3a5f;
            page-break-after: avoid;
          }

          h3 {
            margin-top: 22px;
            margin-bottom: 8px;
            font-size: 13pt;
            color: #334155;
            page-break-after: avoid;
          }

          h4, h5, h6 {
            color: #334155;
            page-break-after: avoid;
          }

          p {
            margin: 10px 0;
          }

          ul, ol {
            padding-left: 26px;
            margin: 12px 0;
          }

          li {
            margin: 5px 0;
            padding-left: 3px;
          }

          strong {
            color: #172554;
          }

          blockquote {
            margin: 18px 0;
            padding: 12px 18px;
            border-left: 4px solid #93a9c8;
            background: #f5f8fc;
            color: #475569;
          }

          code {
            padding: 2px 5px;
            border-radius: 4px;
            background: #f1f5f9;
            font-family: Consolas, monospace;
            font-size: 9.5pt;
          }

          pre {
            padding: 14px;
            overflow-wrap: anywhere;
            white-space: pre-wrap;
            border-radius: 8px;
            background: #f1f5f9;
          }

          pre code {
            padding: 0;
            background: transparent;
          }

          table {
            width: 100%;
            border-collapse: collapse;
            margin: 18px 0;
            font-size: 9.5pt;
          }

          th, td {
            border: 1px solid #dbe3ee;
            padding: 9px 11px;
            text-align: left;
            vertical-align: top;
          }

          th {
            background: #eff4fa;
            color: #1e3a5f;
            font-weight: 700;
          }

          tr {
            page-break-inside: avoid;
          }

          hr {
            border: 0;
            border-top: 1px solid #dbe3ee;
            margin: 24px 0;
          }

          @page {
            size: A4;
            margin: 18mm 16mm;
          }

          @media print {
            body {
              max-width: none;
              margin: 0;
              padding: 0;
              print-color-adjust: exact;
              -webkit-print-color-adjust: exact;
            }

            h1, h2, h3 {
              page-break-after: avoid;
            }

            p, li, blockquote {
              orphans: 3;
              widows: 3;
            }
          }
        </style>
      </head>

      <body>
        <h1>${escapedTitle}</h1>
        <main>${renderedContent}</main>

        <script>
          window.onload = () => {
            window.print();
          };
        <\/script>
      </body>
    </html>
  `);

  printWindow.document.close();
}