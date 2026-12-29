"""Ограниченные варианты действий и проверка гипотетического ресурсного плана."""
from copy import deepcopy

EPS = 1e-6

def rounded(x):
    return round(x, 6)

def fmt(x):
    return f"{x:g}"

def option(id_, kind, **fields):
    return {"option_id": id_, "kind": kind, **fields}

def build_contexts(data, issues, loads):
    """Только факты и структурированные варианты, без готового текста рекомендаций."""
    tasks = {t["id"]: (p, t) for p in data["projects"] for t in p["tasks"]}
    projects = {p["id"]: p for p in data["projects"]}
    resources = {r["resource_id"]: r for r in loads}
    out = {}
    for i in issues:
        iid, facts, role = i["id"], deepcopy(i["evidence"]), i["agent"]
        if role == "resources":
            source = facts["resource_id"]
            options = []
            for item in facts["tasks"]:
                p, t = tasks[item["task_id"]]
                for d in t.get("delegation", []):
                    target = resources[d["resource_id"]]
                    spare = max(0, target["capacity"] - target["hours"])
                    hours = rounded(min(facts["excess_hours"], item["hours"], d["max_hours"], spare))
                    if hours > EPS:
                        options.append(option(f"{iid}:D:{t['id']}:{d['resource_id']}", "delegate_hours",
                            project_id=p["id"], task_id=t["id"], task_name=t["name"],
                            from_resource=source, to_resource=d["resource_id"], hours=hours,
                            recipient_load=target["hours"], recipient_capacity=target["capacity"],
                            source_excess_after=rounded(facts["excess_hours"]-hours),
                            task_due=t["due"]))
            options.sort(key=lambda c:(c["source_excess_after"], c["option_id"]))
            options = options[:6]
            options.append(option(f"{iid}:ESC", "escalate_capacity", resource_id=source, excess_hours=facts["excess_hours"]))
            facts["eligible_transfers_available"] = len(options)-1
        elif role == "schedule":
            p,t = tasks[facts["task_id"]]
            facts.update(task_name=t["name"], project_name=p["name"], assignee=t["resource_id"], week_hours=t["week_hours"])
            if facts["days_to_due"] < 0:
                kinds = ["recover_delay", "escalate_blocker"]
            else:
                kinds = ["confirm_readiness", "review_blockers"]
            options = [option(f"{iid}:{k}", k, task_id=t["id"]) for k in kinds]
        else:
            p = projects[facts["project_id"]]
            facts.update(project_name=p["name"], missing_to_target=max(0,p["registration_target"]-p["registered"]))
            options = [option(f"{iid}:{k}", k, project_id=p["id"]) for k in ["review_outreach", "review_registration_funnel"]]
        out[iid] = {"id":iid, "role":role, "priority":i["priority"], "facts":facts, "options":options}
    return out

def default_selection(context):
    """Детерминированный контроль: лучший из локально допустимых вариантов по списку."""
    return {"id":context["id"], "option_id":context["options"][0]["option_id"],
            "rationale":"Выбор первого варианта в порядке заранее заданного правила."}

def format_action(candidate, context):
    f = context["facts"]
    k = candidate["kind"]
    if k == "delegate_hours":
        return (f"Предложить делегирование {fmt(candidate['hours'])} ч задачи {candidate['task_id']} "
                f"«{candidate['task_name']}» ресурсу {candidate['to_resource']} вместо {candidate['from_resource']}, "
                f"сохранив задачу в проекте {candidate['project_id']}. Подтвердить согласие и готовность сотрудника.")
    if k == "escalate_capacity":
        return f"Согласовать дополнительные доступные часы или изменить план работ ресурса {f['resource_id']}; перегрузка {fmt(f['excess_hours'])} ч пока не устранена."
    if k == "recover_delay":
        return f"Уточнить блокирующие причины задачи {f['task_id']} «{f['task_name']}», подтвердить исполнителя {f['assignee']} и согласовать восстановительный план; срок не менять без решения руководителя."
    if k == "escalate_blocker":
        return f"Эскалировать просрочку задачи {f['task_id']} «{f['task_name']}» руководителю проекта {f['project_id']} для оперативного решения."
    if k == "confirm_readiness":
        return f"Запросить у {f['assignee']} подтверждение готовности задачи {f['task_id']} «{f['task_name']}» к сроку {f['due']}."
    if k == "review_blockers":
        return f"Проверить оставшиеся работы и блокирующие зависимости задачи {f['task_id']} «{f['task_name']}»; согласовать необходимую поддержку."
    if k == "review_outreach":
        return f"Для проекта {f['project_id']} проверить действующие каналы информирования и согласовать дополнительные активности; до полной цели не хватает {f['missing_to_target']} регистраций."
    if k == "review_registration_funnel":
        return f"Для проекта {f['project_id']} запросить данные по этапам регистрационной воронки, выявить возможные точки потери участников и согласовать действия; прогноз не рассчитан."
    raise ValueError(f"Неизвестный тип действия: {k}")

class PlanVerifier:
    """Ресурсный реестр на одном срезе; не изменяет реальные проекты."""
    def __init__(self, data, loads):
        self.hours = {r["resource_id"]: r["hours"] for r in loads}
        self.initial_hours = dict(self.hours)
        self.capacity = {r["resource_id"]: r["capacity"] for r in loads}
        self.tasks = {t["id"]: (p["id"], t) for p in data["projects"] for t in p["tasks"]}
        self.delegated = {}
        self.delegation_by_target = {}

    def _transfer(self, c, context):
        src, dst, h, tid = c["from_resource"], c["to_resource"], c["hours"], c["task_id"]
        errors=[]
        project, task = self.tasks[tid]
        allowed = {d["resource_id"]: d["max_hours"] for d in task.get("delegation", [])}
        remaining = task["week_hours"]-self.delegated.get(tid,0)
        remaining_for_target = allowed.get(dst,0)-self.delegation_by_target.get((tid,dst),0)
        if c["project_id"] != project or task["resource_id"] != src or src != context["facts"]["resource_id"] or dst == src:
            errors.append("Неверная связь задачи, проекта или ресурса.")
        if task["status"] == "done" or dst not in allowed:
            errors.append("Делегирование не разрешено.")
        if h <= EPS or h > remaining_for_target+EPS or h > remaining+EPS:
            errors.append("Превышен допустимый объём делегирования.")
        if self.hours[dst]+h > self.capacity[dst]+EPS:
            errors.append("Получатель будет перегружен с учётом уже выбранных действий.")
        before = max(0, self.hours[src]-self.capacity[src])
        if h > self.hours[src]+EPS or h > before+EPS or before <= EPS:
            errors.append("Действие не соответствует текущему объёму перегрузки.")
        if errors:
            return {"status":"rejected", "checks":errors}
        source_before, target_before = self.hours[src], self.hours[dst]
        self.hours[src] = rounded(source_before-h)
        self.hours[dst] = rounded(target_before+h)
        self.delegated[tid] = rounded(self.delegated.get(tid,0)+h)
        self.delegation_by_target[(tid,dst)] = rounded(self.delegation_by_target.get((tid,dst),0)+h)
        after=max(0,self.hours[src]-self.capacity[src])
        return {"status":"capacity_verified","checks":["Разрешение делегирования задано во входных данных.",
            "Общий объём трудозатрат сохранён.", "Лимит получателя не превышен.", "Проект и срок задачи не изменены."],
            "effect":{"task_id":tid,"project_id":project,"hours":h,
                      "source":src,"source_before":source_before,"source_after":self.hours[src],
                      "source_capacity":self.capacity[src],"target":dst,"target_before":target_before,
                      "target_after":self.hours[dst],"target_capacity":self.capacity[dst],
                      "excess_before":rounded(before),"excess_after":rounded(after)}}

    def verify(self, context, proposal):
        candidates = {c["option_id"]:c for c in context["options"]}
        candidate = candidates.get(proposal["option_id"])
        if candidate is None:
            v = {"status":"rejected","checks":["Выбранный идентификатор отсутствует среди разрешённых вариантов."]}
        elif candidate["kind"] == "delegate_hours":
            v = self._transfer(candidate, context)
        else:
            v = {"status":"manual_review","checks":["Действие относится к выявленному сигналу.",
                "Эффект количественно не установлен; требуются решение и проверка руководителя."]}
        if v["status"] == "rejected":
            alternative = next((c for c in context["options"] if c["kind"] == "escalate_capacity"), None)
            action = format_action(alternative,context) if alternative else "Передать сигнал руководителю для ручного решения."
            return {"selected_option": None,"proposed_option_id":proposal["option_id"],"action":action,
                    "verification":v,"fallback":True}
        return {"selected_option":candidate,"proposed_option_id":proposal["option_id"],
                "action":format_action(candidate,context),"verification":v,"fallback":False}

    def forecast(self):
        return [{"resource_id":r,"before_hours":self.initial_hours[r],"after_hours":self.hours[r],
                 "capacity":self.capacity[r],
                 "excess_before":rounded(max(0,self.initial_hours[r]-self.capacity[r])),
                 "excess_after":rounded(max(0,self.hours[r]-self.capacity[r]))} for r in self.hours]
