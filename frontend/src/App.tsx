import { useEffect, useState } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { TooltipProvider } from "@/components/ui/tooltip";
import { Header } from "@/features/Header";
import { Screens } from "@/features/Screens";
import { Sidebar } from "@/features/Sidebar";
import { Metrics } from "@/features/Metrics";
import { Errors } from "@/features/Errors";
import { LangContext, useT, type Lang } from "@/lib/i18n";
import { post, usePoll, type Stage, type Status } from "@/lib/api";

type Config = {
  lang: Lang;
  test: string;
  rate: number;
  plan: [number, number][];
};
export default function App() {
  const [lang, setLang] = useState<Lang>("en");
  useEffect(() => {
    fetch("/config")
      .then((r) => r.json())
      .then((c) => setLang(c.lang ?? "en"));
  }, []);
  return (
    <LangContext.Provider value={lang}>
      <Dashboard onLang={setLang} />
    </LangContext.Provider>
  );
}
function Dashboard({ onLang }: { onLang: (l: Lang) => void }) {
  const t = useT();
  const status = usePoll<Status>("/status", 1000);
  const [tab, setTab] = useState("screens");
  const [config, setConfig] = useState<Config>();
  const [stages, setStages] = useState<Stage[]>([]);
  useEffect(() => {
    fetch("/config")
      .then((r) => r.json())
      .then((c: Config) => {
        setConfig(c);
        setStages(
          c.plan.map(([users, minutes], id) => ({ id, users, minutes }))
        );
      });
  }, []);
  const start = async () => {
    const r = await post("/start", {
      test: config?.test,
      rate: config?.rate,
      plan: stages.map((s) => [s.users, s.minutes]),
    });
    if (!r.ok) alert("Refusé : run déjà en cours ou paramètres invalides");
  };
  const errors = status?.metrics.errors ?? [];
  const count = errors.reduce((a, e) => a + e[2], 0);
  return (
    <TooltipProvider>
      <div className="flex h-screen flex-col">
        <Header status={status} onStart={start} onLang={onLang} />
        <div className="grid min-h-0 flex-1 grid-cols-[280px_minmax(0,1fr)]">
          <Sidebar
            status={status}
            stages={stages}
            setStages={setStages}
            config={config}
            onConfig={(c) => config && setConfig({ ...config, ...c })}
          />
          <Tabs
            value={tab}
            onValueChange={setTab}
            className="min-h-0 min-w-0 p-4"
          >
            <TabsList variant="line">
              <TabsTrigger value="screens">{t("screens")}</TabsTrigger>
              <TabsTrigger value="metrics">{t("metrics")}</TabsTrigger>
              <TabsTrigger value="errors">
                {t("errors")}
                {count > 0 && (
                  <span className="font-mono text-destructive">{count}</span>
                )}
              </TabsTrigger>
            </TabsList>
            <TabsContent
              value="screens"
              forceMount
              className="min-h-0 data-[state=inactive]:hidden"
            >
              <Screens status={status} active={tab === "screens"} />
            </TabsContent>
            <TabsContent
              value="metrics"
              className="min-h-0 overflow-auto animate-in fade-in"
            >
              <Metrics status={status} />
            </TabsContent>
            <TabsContent
              value="errors"
              className="min-h-0 overflow-auto animate-in fade-in"
            >
              <Errors errors={errors} />
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </TooltipProvider>
  );
}
