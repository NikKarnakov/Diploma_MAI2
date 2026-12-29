"""Оркестратор MVP 0.3: независимые режимы 0.2.1 и ограниченное согласование."""
import time
from hf_backend import HF_MODES, HFNegotiationClient, MODEL_ID
from independent_agents import analyze as independent_analyze, Ollama, ContractError, parse_choice, check_rows
from negotiation import coordinate, NegotiationOllama

def analyze(data,mode="coordinated",model="qwen2.5:3b",provider=None,adapter_path=None):
    if mode in ("demo","verified","legacy_ollama","ollama"):
        return independent_analyze(data,mode,model,provider)
    if mode not in ("coordinated","coordinated_ollama",*HF_MODES):
        raise ValueError("Неизвестный режим")
    started=time.perf_counter()
    if mode in HF_MODES:
        model=MODEL_ID
        # Валидация входа до дорогой загрузки модели.
        from portfolio import validate
        validate(data)
        client=provider or HFNegotiationClient(mode=="coordinated_qlora",adapter_path)
        client.prepare()
    else:
        client=(provider or NegotiationOllama(model)) if mode=="coordinated_ollama" else None
    base_mode="ollama" if client else "verified"
    initial=independent_analyze(data,base_mode,model,client,review_enabled=False)
    initial_calls=initial["llm_calls"]
    before=time.perf_counter()
    coord=coordinate(data,initial,client)
    elapsed=round(1000*(time.perf_counter()-before),2)
    result={**initial,**{k:v for k,v in coord.items() if k not in ("logical_calls","contexts")}}
    result.update(version="0.4" if mode in HF_MODES else "0.3",mode=mode)
    result["initial_forecast_loads"]=initial["forecast_loads"]
    result["initial_verification_summary"]=initial["verification_summary"]
    result["initial_llm_calls"]=initial_calls
    result["trace"][-1]={"step":"Координатор","detail":"Первоначальный сценарий передан в контур согласования; финальное решение ещё не принято."}
    result["trace"].append({"step":"Согласование ресурсов и сроков","detail":
        f"Конфликтов: {coord['negotiation_summary']['cases']}; раундов: {coord['negotiation_summary']['rounds']}; сообщений: {coord['negotiation_summary']['messages']}.",
        "ms":elapsed})
    calls=initial_calls+coord["logical_calls"]
    if client and result["issues"]:
        t0=time.perf_counter()
        compact=[{"id":i["id"],"role":i["agent"],"project_ids":i["project_ids"],"selected_option":i["selected_option"],
                   "verification_status":i["verification"]["status"]} for i in result["issues"]]
        for issue in result["issues"]:
            others=[r for r in compact if r["id"]!=issue["id"]]
            others.sort(key=lambda r:(not bool(set(r["project_ids"]) & set(issue["project_ids"])),r["id"]))
            record={"id":issue["id"],"facts":coord["contexts"][issue["id"]]["facts"],"selected_option":issue["selected_option"],
                    "action":issue["action"],"rationale":issue["rationale"],"verification":issue["verification"],
                    "other_actions":others[:8]}
            rows=client.review([record]);calls+=1
            try:
                review=check_rows(rows,[record],["id","verdict","reason"])[issue["id"]]
                if review["verdict"] not in ("review","ok"):
                    raise ValueError("Неизвестный вердикт")
                issue["model_review"]=review
            except ValueError as e:
                raise RuntimeError(f"Рецензент: {e}") from e
        result["trace"].append({"step":"Агент-рецензент после согласования","detail":"Консультативно оценил итоговые рекомендации; не меняет численные проверки.",
                                "ms":round(1000*(time.perf_counter()-t0),2)})
    f=result["forecast_loads"]
    result["verification_summary"]={
        "capacity_verified":sum(i["verification"]["status"]=="capacity_verified" for i in result["issues"]),
        "manual_review":sum(i["verification"]["status"]=="manual_review" for i in result["issues"]),
        "rejected":sum(i["verification"]["status"]=="rejected" for i in result["issues"]),
        "model_review_flags":sum(i.get("model_review",{}).get("verdict")=="review" for i in result["issues"]),
        "excess_before":round(sum(x["excess_before"] for x in f),6),
        "excess_after":round(sum(x["excess_after"] for x in f),6)}
    events=getattr(client,"contract_events",[]) if client else []
    result["model_protocol"]={"invalid_responses":len(events),"fallbacks":sum(e["fallback"] for e in events),"events":events}
    result["llm_calls"]=getattr(client,"calls",calls) if client else 0
    if mode in HF_MODES:
        result["inference"]=client.metadata()
    result["elapsed_ms"]=round(1000*(time.perf_counter()-started),2)
    result["trace"].append({"step":"Координатор","detail":"Итоговый сценарий рассчитан заново; расхождения и раунды сохранены. Фактических изменений нет."})
    return result
