import { useState, type ReactNode } from "react";
import { Download, Languages, Play, Square } from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { LANGS, useT, type Lang } from "@/lib/i18n";
import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { clock, elapsed, post, type Status } from "@/lib/api";

function Action({
  label,
  children,
  ...props
}: { label: string; children: ReactNode } & React.ComponentProps<
  typeof Button
>) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <Button size="icon-sm" variant="ghost" aria-label={label} {...props}>
          {children}
        </Button>
      </TooltipTrigger>
      <TooltipContent>{label}</TooltipContent>
    </Tooltip>
  );
}
export function Header({
  status,
  onStart,
  onLang,
}: {
  status?: Status;
  onStart: () => void;
  onLang: (l: Lang) => void;
}) {
  const t = useT();
  const [stopped, setStopped] = useState(false);
  const el = elapsed(status),
    pct = status?.duration ? Math.min(100, (100 * el) / status.duration) : 0;
  const running = !!status?.running;
  return (
    <header className="relative flex h-12 items-center gap-3 border-b px-4 text-sm">
      <h1 className="w-60 font-semibold tracking-tight">RF Load</h1>
      <span
        className={`size-2 rounded-full ${
          running ? "animate-pulse bg-ok" : "bg-muted-foreground/40"
        }`}
      />
      <span className="text-muted-foreground">
        {t(running ? "running" : status?.start ? "done" : "ready")}
      </span>
      <span className="font-mono">
        {clock(el)}
        <span className="text-muted-foreground">
          {" "}
          / {clock(status?.duration ?? 0)} · {Math.floor(pct)} %
        </span>
      </span>
      <div className="ml-auto flex gap-1">
        <Action
          label={t("download")}
          onClick={() => location.assign("/download")}
        >
          <Download />
        </Action>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button size="icon-sm" variant="ghost" aria-label="Language">
              <Languages />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            {Object.entries(LANGS).map(([code, name]) => (
              <DropdownMenuCheckboxItem
                key={code}
                onSelect={() => onLang(code as Lang)}
              >
                {name}
              </DropdownMenuCheckboxItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>
        {running ? (
          <Button
            size="sm"
            className="stop-btn bg-red-100 text-red-700 hover:bg-red-200 dark:bg-red-950 dark:text-red-300"
            onClick={() => {
              post("/stop");
              setStopped(true);
            }}
          >
            <Square />
            {t(stopped ? "force" : "stop")}
          </Button>
        ) : (
          <Button
            size="sm"
            className="start-btn bg-green-100 text-green-700 hover:bg-green-200 dark:bg-green-950 dark:text-green-300"
            onClick={() => {
              setStopped(false);
              onStart();
            }}
          >
            <Play />
            {t("start")}
          </Button>
        )}
      </div>
      <div
        className="absolute bottom-[-1px] left-0 h-0.5 bg-ok transition-[width] duration-1000 ease-linear"
        style={{ width: `${pct}%` }}
      />
    </header>
  );
}
