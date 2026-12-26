import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Globe, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { useT } from "@/lib/i18n";
import { post, useScreens, type Status, type Vu } from "@/lib/api";
import { cn } from "@/lib/utils";

function Screen({
  n,
  vu,
  img,
  onClick,
}: {
  n: string;
  vu: Vu;
  img?: string;
  onClick?: () => void;
}) {
  const t = useT(),
    [kw, ...args] = vu.step.split("\t");
  return (
    <figure
      onClick={onClick}
      className={cn(
        "flex h-full min-h-0 flex-col overflow-hidden rounded-md border animate-in fade-in duration-300 transition-colors hover:border-ring",
        vu.status.startsWith("FAIL") && "border-destructive"
      )}
    >
      <figcaption className="flex items-center gap-2 border-b px-2 py-1 text-xs whitespace-nowrap">
        <span
          className={cn(
            "size-1.5 rounded-full bg-muted-foreground/40",
            vu.status === "en cours" && "bg-foreground",
            vu.status.startsWith("PASS") && "bg-ok",
            vu.status.startsWith("FAIL") && "bg-destructive"
          )}
        />
        <b className="font-medium">VU {n}</b>
        <span className="text-muted-foreground">
          it. {vu.iter},{" "}
          {vu.status
            .replace("en cours", t("running"))
            .replace("terminé", t("done"))}
        </span>
        <code className="ml-auto truncate font-[Consolas,Menlo,monospace] whitespace-pre text-[#795e26] dark:text-[#dcdcaa]">
          {kw}
          <span className="text-[#001080] dark:text-[#9cdcfe]">
            {args.map((a) => "    " + a).join("")}
          </span>
        </code>
      </figcaption>
      <div className="flex items-center gap-1 bg-muted px-2 py-0.5 font-mono text-[11px] text-muted-foreground">
        <Globe className="size-3" />
        <span className="truncate">{vu.url || "about:blank"}</span>
      </div>
      {img ? (
        <img
          src={img}
          alt={`Écran du VU ${n}`}
          className="min-h-0 w-full flex-1 object-contain"
        />
      ) : (
        <div className="grid flex-1 place-items-center bg-zinc-950">
          <Loader2 className="animate-spin text-zinc-400" />
        </div>
      )}
    </figure>
  );
}
export function Screens({
  status,
  active,
}: {
  status?: Status;
  active: boolean;
}) {
  const [page, setPage] = useState(0),
    [zoom, setZoom] = useState<string | null>(null);
  const images = useScreens();
  const all = Object.entries(status?.vus ?? {}).sort((a, b) => +a[0] - +b[0]);
  const pages = Math.max(1, Math.ceil(all.length / 9)),
    current = Math.min(page, pages - 1);
  const shown = all.slice(current * 9, current * 9 + 9);
  useEffect(() => {
    post("/watch", {
      vus: active && !document.hidden ? shown.map(([n]) => +n) : [],
    });
  }, [status, active, current]);
  const cols = shown.length < 2 ? 1 : shown.length < 5 ? 2 : 3,
    rows = shown.length < 3 ? 1 : shown.length < 7 ? 2 : 3;
  return (
    <div className="flex h-full flex-col gap-2">
      <div
        className="grid min-h-0 flex-1 gap-2"
        style={{
          gridTemplateColumns: `repeat(${cols},minmax(0,1fr))`,
          gridTemplateRows: `repeat(${rows},minmax(0,1fr))`,
        }}
      >
        {shown.map(([n, vu]) => (
          <Screen
            key={n}
            n={n}
            vu={vu}
            img={images[n]}
            onClick={() => setZoom(n)}
          />
        ))}
      </div>
      {pages > 1 && (
        <nav className="flex justify-center gap-1">
          <Button
            size="icon"
            variant="ghost"
            aria-label="Précédent"
            disabled={!current}
            onClick={() => setPage(current - 1)}
          >
            <ChevronLeft />
          </Button>
          {Array.from({ length: pages }, (_, i) => (
            <Button
              key={i}
              size="icon"
              variant={i === current ? "default" : "ghost"}
              onClick={() => setPage(i)}
            >
              {i + 1}
            </Button>
          ))}
          <Button
            size="icon"
            variant="ghost"
            aria-label="Suivant"
            disabled={current === pages - 1}
            onClick={() => setPage(current + 1)}
          >
            <ChevronRight />
          </Button>
        </nav>
      )}
      <Dialog open={!!zoom} onOpenChange={() => setZoom(null)}>
        <DialogContent
          className="h-[90vh] sm:max-w-[90vw]"
          aria-describedby={undefined}
        >
          <DialogTitle>VU {zoom}</DialogTitle>
          {zoom && status?.vus[zoom] && (
            <Screen n={zoom} vu={status.vus[zoom]} img={images[zoom]} />
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
