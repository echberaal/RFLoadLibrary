import { Plus, Trash2 } from "lucide-react";
import {
  Area,
  ComposedChart,
  Line,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  XAxis,
  YAxis,
} from "recharts";
import { useT } from "@/lib/i18n";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { elapsed, type Stage, type Status } from "@/lib/api";

function Chart({
  plan,
  status,
}: {
  plan: [number, number][];
  status?: Status;
}) {
  let t = 0;
  const planned = plan.flatMap(([u, m]) => [
    { t, plan: u },
    { t: (t += m * 60), plan: u },
  ]);
  const now = elapsed(status);
  const data = [
    ...planned,
    ...(status?.history ?? []).map(([t, real]) => ({ t, real })),
  ].sort((a, b) => a.t - b.t);
  return (
    <ResponsiveContainer width="100%" height={190}>
      <ComposedChart data={data} margin={{ left: -30, top: 8, right: 8 }}>
        <XAxis
          type="number"
          dataKey="t"
          domain={[0, t || 1]}
          tickFormatter={(v) =>
            `${Math.floor(v / 60)}:${String(Math.round(v % 60)).padStart(
              2,
              "0"
            )}`
          }
          fontSize={10}
        />
        <YAxis allowDecimals={false} fontSize={10} />
        {now > 0 && (
          <ReferenceArea
            x1={0}
            x2={Math.min(now, t)}
            fill="#86efac"
            fillOpacity={0.45}
          />
        )}
        <Area
          dataKey="real"
          stroke="var(--ok)"
          fill="var(--ok)"
          fillOpacity={0.15}
          connectNulls
        />
        <Line
          dataKey="plan"
          stroke="var(--muted-foreground)"
          strokeDasharray="4 3"
          dot={false}
          connectNulls
        />
        {now > 0 && (
          <ReferenceLine x={now} stroke="var(--ok)" strokeWidth={1} />
        )}
      </ComposedChart>
    </ResponsiveContainer>
  );
}
type Props = {
  stages: Stage[];
  setStages: (s: Stage[]) => void;
  status?: Status;
  config?: { test: string; rate: number };
  onConfig: (c: { test?: string; rate?: number }) => void;
};
export function Sidebar({
  stages,
  setStages,
  status,
  config,
  onConfig,
}: Props) {
  const t = useT(),
    locked = !!status?.running;
  const edit = (id: number, key: "users" | "minutes", v: number) =>
    setStages(stages.map((s) => (s.id === id ? { ...s, [key]: v } : s)));
  return (
    <aside className="flex min-h-0 flex-col gap-3 overflow-y-auto border-r p-4 text-sm">
      <label className="grid gap-1 text-muted-foreground">
        {t("test")}
        <Input
          className="font-mono text-foreground"
          disabled={locked}
          value={config?.test ?? ""}
          onChange={(e) => onConfig({ test: e.target.value })}
        />
      </label>
      <label className="grid gap-1 text-muted-foreground">
        {t("rate")}
        <Input
          type="number"
          min={0.1}
          step={0.1}
          className="text-foreground"
          disabled={locked}
          value={config?.rate ?? 1}
          onChange={(e) => onConfig({ rate: +e.target.value })}
        />
      </label>
      <h2 className="mt-3 font-medium">{t("stages")}</h2>
      {stages.map((s) => (
        <div
          key={s.id}
          className="flex items-center gap-2 text-sm animate-in slide-in-from-right-4 fade-in"
        >
          <Input
            type="number"
            min={0}
            max={50}
            value={s.users}
            disabled={locked}
            onChange={(e) => edit(s.id, "users", +e.target.value)}
            className="w-16"
          />
          VU
          <Input
            type="number"
            min={0.5}
            step={0.5}
            value={s.minutes}
            disabled={locked}
            onChange={(e) => edit(s.id, "minutes", +e.target.value)}
            className="w-20"
          />
          min
          <Button
            size="icon"
            variant="ghost"
            aria-label="Supprimer le palier"
            disabled={locked}
            onClick={() => setStages(stages.filter((x) => x.id !== s.id))}
            className="ml-auto text-muted-foreground transition-colors hover:text-destructive"
          >
            <Trash2 />
          </Button>
        </div>
      ))}
      <Button
        variant="ghost"
        size="sm"
        className="justify-start text-muted-foreground"
        disabled={locked}
        onClick={() =>
          setStages([...stages, { id: Date.now(), users: 5, minutes: 10 }])
        }
      >
        <Plus />
        {t("add")}
      </Button>
      <h2 className="mt-3 font-medium">{t("chart")}</h2>
      <Chart
        plan={locked ? status!.plan : stages.map((s) => [s.users, s.minutes])}
        status={status}
      />
    </aside>
  );
}
