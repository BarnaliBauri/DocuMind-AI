
import { FileText } from "lucide-react";

interface FileTypeIconProps {
  fileType?: string;
  filename?: string;
  size?: number;
  className?: string;
}

export default function FileTypeIcon({
  fileType = "",
  filename = "",
  size = 21,
  className = "",
}: FileTypeIconProps) {
  const type = `${fileType} ${filename}`.toLowerCase();

  const isPdf = type.includes("pdf");
  const isDocx =
    type.includes("docx") ||
    type.includes("wordprocessingml") ||
    type.includes("msword");
  const isTxt = type.includes("txt") || type.includes("text/plain");

  const config = isPdf
    ? {
        label: "PDF",
        styles: "border-red-100 bg-red-50 text-red-600",
      }
    : isDocx
      ? {
          label: "W",
          styles: "border-blue-100 bg-blue-50 text-blue-600",
        }
      : isTxt
        ? {
            label: "TXT",
            styles: "border-emerald-100 bg-emerald-50 text-emerald-600",
          }
        : {
            label: "FILE",
            styles: "border-slate-200 bg-slate-50 text-slate-600",
          };

  return (
    <div
      className={`relative flex h-12 w-11 shrink-0 flex-col items-center justify-center rounded-xl border ${config.styles} ${className}`}
      title={`${config.label} document`}
      aria-label={`${config.label} document`}
    >
      <FileText size={size} strokeWidth={2} />
      <span className="mt-0.5 text-[8px] font-extrabold tracking-wide">
        {config.label}
      </span>
    </div>
  );
}
