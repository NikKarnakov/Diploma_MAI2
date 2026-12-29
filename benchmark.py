"""Локальный сравнительный прогон. Все исходные JSON и время сохраняются."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median
from agents import analyze
from hf_backend import HF_MODES, MODEL_ID
from negotiation import schedule_check

ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description="Сравнить режимы на идентичном входном срезе")
    parser.add_argument("--input",type=Path,default=ROOT/"data/portfolio.json")
    parser.add_argument("--out",type=Path,default=ROOT/"examples/benchmark")
    parser.add_argument("--runs",type=int,default=3)
    parser.add_argument("--include-llm",action="store_true",help="Выполнить реальные локальные вызовы LLM")
    parser.add_argument("--model",default="qwen2.5:3b")
    parser.add_argument("--modes",help="Список режимов через запятую; по умолчанию verified,coordinated")
    parser.add_argument("--adapter",type=Path)
    args=parser.parse_args()
    if not 1<=args.runs<=20:
        parser.error("--runs: от 1 до 20")
    data=json.loads(args.input.read_text(encoding="utf-8-sig"))
    modes=args.modes.split(",") if args.modes else ["verified","coordinated"]+(["ollama","coordinated_ollama"] if args.include_llm else [])
    allowed={"demo","verified","coordinated","legacy_ollama","ollama","coordinated_ollama",*HF_MODES}
    if len(set(modes))!=len(modes) or any(m not in allowed for m in modes):
        parser.error("Неверные или повторяющиеся режимы --modes")
    if any("ollama" in m or m in HF_MODES for m in modes) and not args.include_llm:
        parser.error("Для режимов LLM добавьте --include-llm")
    args.out.mkdir(parents=True,exist_ok=True)
    records=[]
    for mode in modes:
        for index in range(1,args.runs+1):
            print(f"{mode}: запуск {index}/{args.runs}",flush=True)
            row={"mode":mode,"run":index,"model":MODEL_ID if mode in HF_MODES else args.model if "ollama" in mode else "",
                 "signals":None,"calls":None,"elapsed_ms":None,"capacity_verified":None,
                 "manual_review":None,"rejected":None,"model_review_flags":None,"excess_before":None,
                 "excess_after":None,"invalid_responses":None,"protocol_fallbacks":None,
                 "selected_calendar_violations":None,"selected_calendar_unknown":None,"selected_delegations":None,
                 "rounds":None,"messages":None,"changed_actions":None,"calendar_blocked":None,
                 "capacity_blocked":None,"agreements":None,"policy_arbitrations":None,"manual_cases":None,
                 "initial_excess_after":None,"base_calls":None,"adapter_calls":None,"preparation_ms":None,"error":""}
            try:
                result=analyze(data,mode,args.model,adapter_path=args.adapter)
                row.update(signals=result["summary"]["signals"],calls=result["llm_calls"],elapsed_ms=result["elapsed_ms"])
                row.update(result.get("verification_summary",{}))
                if "inference" in result:
                    row.update({k:result["inference"][k] for k in ("base_calls","adapter_calls","preparation_ms")})
                if "model_protocol" in result:
                    row.update(invalid_responses=result["model_protocol"]["invalid_responses"],protocol_fallbacks=result["model_protocol"]["fallbacks"])
                if result.get("verification_summary") is not None:
                    selected=[i["selected_option"] for i in result["issues"] if i.get("selected_option") and i["selected_option"]["kind"]=="delegate_hours"]
                    statuses=[schedule_check(data,o)["status"] for o in selected]
                    row.update(selected_calendar_violations=statuses.count("blocked"),selected_calendar_unknown=statuses.count("uncertain"),selected_delegations=len(selected))
                n=result.get("negotiation_summary")
                if n:
                    row.update({k:n[k] for k in ("rounds","messages","changed_actions","calendar_blocked","capacity_blocked",
                          "agreements","policy_arbitrations","manual_cases","initial_excess_after")})
                raw=result
            except (RuntimeError,ValueError) as err:
                row["error"]=str(err)
                raw={"mode":mode,"run":index,"error":str(err),"model":MODEL_ID if mode in HF_MODES else args.model if "ollama" in mode else None}
                print("Ошибка:",err,flush=True)
            (args.out/f"{mode}_{index}.json").write_text(json.dumps(raw,ensure_ascii=False,indent=2),encoding="utf-8")
            records.append(row)
    with (args.out/"runs.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(records[0]))
        writer.writeheader(); writer.writerows(records)
    summary={}
    for mode in modes:
        subset=[r for r in records if r["mode"]==mode]
        ok=[r for r in subset if not r["error"]]
        summary[mode]={"successful_runs":len(ok),"failed_runs":len(subset)-len(ok),
                       "median_elapsed_ms":median(r["elapsed_ms"] for r in ok) if ok else None,
                       "median_calls":median(r["calls"] for r in ok) if ok else None}
        for key in ("excess_after","selected_calendar_violations","selected_calendar_unknown","rounds","messages"):
            values=[r[key] for r in ok if r[key] is not None]
            summary[mode]["median_"+key]=median(values) if values else None
    (args.out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    (args.out/"input.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    print("Результаты:",args.out)

if __name__=="__main__":
    main()
