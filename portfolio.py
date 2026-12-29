"""Проверка данных и воспроизводимые инструменты анализа портфеля."""
from datetime import date
import math
import re

STATUSES = {"todo", "in_progress", "done"}
ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")

def validate(data):
    def require(condition, msg):
        if not condition:
            raise ValueError(msg)
    def obj(value, field):
        require(isinstance(value, dict), f"{field}: ожидается объект")
    def arr(value, field):
        require(isinstance(value, list), f"{field}: ожидается список")
    def string(value, field):
        require(isinstance(value, str) and 0 < len(value.strip()) <= 200, f"{field}: ожидается текст до 200 символов")
    def ident(value, seen, field):
        require(isinstance(value, str) and ID.fullmatch(value) is not None, f"{field}: допустимы буквы A-Z, цифры, _ и -")
        require(value not in seen, f"Повторяющийся ID: {value}")
        seen.add(value)
    def dt(value, field):
        try:
            require(isinstance(value, str), f"{field}: ожидается дата")
            parsed = date.fromisoformat(value)
            require(parsed.isoformat() == value, f"{field}: формат YYYY-MM-DD")
        except (ValueError, TypeError):
            raise ValueError(f"{field}: ожидается дата YYYY-MM-DD") from None
        return parsed
    def number(value, field, minimum=0):
        require(type(value) in (int, float) and minimum <= value <= 1000000 and math.isfinite(value), f"{field}: допустимое число от {minimum} до 1000000")
    def integer(value, field, minimum=0):
        number(value, field, minimum)
        require(type(value) is int, f"{field}: ожидается целое число")
    obj(data, "Портфель")
    dt(data.get("as_of"), "as_of")
    arr(data.get("resources"), "resources")
    arr(data.get("projects"), "projects")
    require(len(data["resources"]) <= 50 and 1 <= len(data["projects"]) <= 30, "MVP: до 50 ресурсов и от 1 до 30 проектов")
    resource_ids, project_ids, task_ids = set(), set(), set()
    for r in data["resources"]:
        obj(r, "Ресурс")
        ident(r.get("id"), resource_ids, "Ресурс ID")
        string(r.get("name"), "Ресурс name")
        number(r.get("week_capacity_hours"), "week_capacity_hours")
    for p in data["projects"]:
        obj(p, "Проект")
        ident(p.get("id"), project_ids, "Проект ID")
        string(p.get("name"), "Проект name")
        dt(p.get("event_date"), "event_date")
        integer(p.get("registration_target"), "registration_target", 1)
        integer(p.get("registered"), "registered")
        arr(p.get("tasks"), "tasks")
        require(len(p["tasks"]) <= 100, "MVP: до 100 задач на проект")
        for t in p["tasks"]:
            obj(t, "Задача")
            ident(t.get("id"), task_ids, "Задача ID")
            string(t.get("name"), "Задача name")
            dt(t.get("due"), "due")
            require(t.get("status") in STATUSES if isinstance(t.get("status"), str) else False, "status: todo / in_progress / done")
            require(isinstance(t.get("resource_id"), str) and t["resource_id"] in resource_ids, f"{t['id']}: ресурс отсутствует")
            number(t.get("week_hours"), "week_hours")
            require(t["status"] != "done" or t["week_hours"] == 0, f"{t['id']}: завершённая задача должна иметь week_hours = 0")
            delegation = t.get("delegation", [])
            arr(delegation, f"{t['id']}.delegation")
            require(len(delegation) <= len(resource_ids), f"{t['id']}: слишком много получателей")
            seen = set()
            for item in delegation:
                obj(item, "delegation")
                target = item.get("resource_id")
                require(isinstance(target, str) and target in resource_ids and target != t["resource_id"] and target not in seen,
                        f"{t['id']}: неизвестный, повторный или исходный ресурс делегирования")
                seen.add(target)
                number(item.get("max_hours"), "max_hours")
                require(0 < item["max_hours"] <= t["week_hours"], f"{t['id']}: max_hours должна быть положительной и не превышать week_hours")
                if "confirmed_ready_by" in item:
                    dt(item["confirmed_ready_by"], f"{t['id']}.confirmed_ready_by")

    return data

def issue(code, agent, priority, project_ids, evidence, title, action):
    return {"id": code, "agent": agent, "priority": priority, "project_ids": sorted(set(project_ids)),
            "evidence": evidence, "title": title, "action": action}

def schedule_tool(data):
    """Просроченные незавершённые задачи и сроки в ближайшие 3 дня."""
    now = date.fromisoformat(data["as_of"])
    out = []
    for p in data["projects"]:
        for t in p["tasks"]:
            if t["status"] == "done":
                continue
            days = (date.fromisoformat(t["due"]) - now).days
            evidence = {"project_id": p["id"], "task_id": t["id"], "due": t["due"], "as_of": data["as_of"],
                        "status": t["status"], "days_to_due": days}
            if days < 0:
                out.append(issue(f"S-OVER-{t['id']}", "schedule", "high", [p["id"]], evidence,
                    f"Просрочка: {t['name']} ({-days} дн.)",
                    "Уточнить причину задержки, ответственного и согласовать новый план выполнения."))
            elif days <= 3:
                out.append(issue(f"S-NEAR-{t['id']}", "schedule", "medium", [p["id"]], evidence,
                    f"Близкий срок: {t['name']} ({days} дн.)", "Проверить готовность задачи и подтвердить срок с исполнителем."))
    return out

def resource_tool(data):
    """Суммарные остаточные трудозатраты на ресурс в одном 7-дневном окне."""
    rows, out = [], []
    for r in data["resources"]:
        items = [{"project_id": p["id"], "task_id": t["id"], "hours": t["week_hours"]}
                 for p in data["projects"] for t in p["tasks"]
                 if t["resource_id"] == r["id"] and t["status"] != "done" and t["week_hours"] > 0]
        total = round(sum(i["hours"] for i in items), 6)
        capacity = r["week_capacity_hours"]
        row = {"resource_id": r["id"], "name": r["name"], "hours": total, "capacity": capacity,
               "excess_hours": round(max(0, total-capacity), 6), "tasks": items}
        rows.append(row)
        if total > capacity + 1e-6:
            out.append(issue(f"R-OVER-{r['id']}", "resources", "high", [i["project_id"] for i in items], row,
                f"Перегрузка: {r['name']} (+{row['excess_hours']:g} ч)",
                "Согласовать перенос или перераспределение части трудозатрат между проектами."))
    return out, rows

def registration_tool(data):
    """Сигнал недобора: мероприятие через 0–14 дней и набрано менее 70% цели."""
    now = date.fromisoformat(data["as_of"])
    out = []
    for p in data["projects"]:
        days = (date.fromisoformat(p["event_date"]) - now).days
        fraction = p["registered"] / p["registration_target"]
        if 0 <= days <= 14 and fraction < .7:
            evidence = {"project_id": p["id"], "registered": p["registered"], "target": p["registration_target"],
                        "share_percent": round(100*fraction, 2), "days_to_event": days, "threshold_percent": 70}
            out.append(issue(f"N-LOW-{p['id']}", "registration", "medium", [p["id"]], evidence,
                f"Недобор участников: {p['name']} ({fraction:.0%} цели)",
                "Проверить динамику регистраций и согласовать дополнительные каналы информирования."))
    return out
