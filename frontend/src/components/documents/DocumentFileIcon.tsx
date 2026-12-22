import { FileText } from "lucide-react";

interface DocumentFileIconProps {
  fileName?: string | null;
  fileType?: string | null;
  size?: "sm" | "md" | "lg";
  className?: string;
}

const FILE_STYLES = {
  pdf: { label: "PDF", classes: "border-red-100 bg-red-50 text-red-600" },
  docx: { label: "DOCX", classes: "border-blue-100 bg-blue-50 text-blue-600" },
  txt: { label: "TXT", classes: "border-emerald-100 bg-emerald-50 text-emerald-600" },
  default: { label: "FILE", classes: "border-slate-200 bg-slate-50 text-slate-600" },
} as const;

const SIZE_STYLES = {
  sm: { wrapper: "h-8 w-8 rounded-lg", icon: 14, text: "text-[6px]" },
  md: { wrapper: "h-10 w-10 rounded-xl", icon: 17, text: "text-[7px]" },
  lg: { wrapper: "h-12 w-11 rounded-xl", icon: 21, text: "text-[8px]" },
} as const;

function DocumentFileIcon({
  fileName,
  fileType,
  size = "md",
  className = "",
}: DocumentFileIconProps) {
  const rawType = (fileType || fileName?.split(".").pop() || "")
    .trim()
    .replace(/^\./, "")
    .toLowerCase();
  const style = rawType === "pdf"
    ? FILE_STYLES.pdf
    : rawType === "docx"
      ? FILE_STYLES.docx
      : rawType === "txt"
        ? FILE_STYLES.txt
        : FILE_STYLES.default;
  const dimensions = SIZE_STYLES[size];

  return (
    <div
      role="img"
      aria-label={`${style.label} document`}
      title={`${style.label} document`}
      className={`inline-flex shrink-0 flex-col items-center justify-center border ${dimensions.wrapper} ${style.classes} ${className}`}
    >
      <FileText size={dimensions.icon} strokeWidth={2} />
      <span className={`mt-0.5 font-extrabold leading-none tracking-wide ${dimensions.text}`}>
        {style.label}
      </span>
    </div>
  );
}

export default DocumentFileIcon;
