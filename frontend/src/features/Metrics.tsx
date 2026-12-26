import { DataTable } from "@/components/DataTable";
import { useT } from "@/lib/i18n";
import type { Status } from "@/lib/api";
import { LogTree } from "./LogTree";

export function Metrics({ status }: { status?: Status }) {
  const t = useT();
  if (!status) return null;
  const { passed, failed, metrics: m } = status,
    total = passed + failed;
  const stats = [
    [t("rpm"), m.rate],
    [t("total"), total],
    ["Pass", passed, "text-ok"],
    ["Fails", failed, failed ? "text-destructive" : ""],
    [t("success"), total ? `${((100 * passed) / total).toFixed(1)} %` : "–"],
    [t("median"), m.iter ? `${m.iter[1]} s` : "–"],
    [t("p95"), m.iter ? `${m.iter[2]} s` : "–"],
  ] as const;
  return (
    <div className="space-y-6">
      <dl className="grid grid-cols-4 gap-px overflow-hidden rounded-lg border bg-border xl:grid-cols-7">
        {stats.map(([label, value, color]) => (
          <div key={label} className="bg-background p-3">
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className={`font-mono text-2xl tabular-nums ${color ?? ""}`}>
              {value}
            </dd>
          </div>
        ))}
        <div className="bg-background xl:hidden" />
      </dl>
      <DataTable
        data={m.tests}
        columns={[
          { id: "test", header: "Test case", accessorFn: (r) => r[0] },
          { id: "pass", header: "Pass", accessorFn: (r) => r[1] },
          { id: "fail", header: "Fail", accessorFn: (r) => r[2] },
          ...[t("avg"), "P50", "P95", "Max"].map((header, i) => ({
            id: header,
            header: `${header} (s)`,
            accessorFn: (r: (typeof m.tests)[number]) => r[3]?.[i] ?? 0,
          })),
        ]}
      />
      <LogTree />
    </div>
  );
}
