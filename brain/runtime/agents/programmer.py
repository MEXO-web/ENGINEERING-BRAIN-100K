"""وكيل كتابة الكود: يكتب ملف المصدر فقط، ولا يراجع ولا يختبر."""
from __future__ import annotations

import re

from .base import Agent, AgentContext, AgentOutcome

ARRAY = [3, 8, 15, 4, -2]

CPP_TEMPLATE = """// {title}
#include <iostream>
#include <vector>

int sum(const std::vector<int>& numbers) {{
    int total = {seed};
    for (int value : numbers) {{
        total += value;
    }}
    return total;
}}

int main() {{
    std::vector<int> numbers = {{{values}}};
    std::cout << sum(numbers) << std::endl;
    return 0;
}}
"""

PY_TEMPLATE = '''""" {title} """

def sum_numbers(numbers):
    total = {seed}
    for value in numbers:
        total += value
    return total


def main():
    numbers = [{values}]
    print(sum_numbers(numbers))


if __name__ == "__main__":
    main()
'''


class ProgrammerAgent(Agent):
    agent_id = "prog.coder"
    role_ar = "كتابة الكود"
    write_prefixes = ["src/"]

    def _language(self, request: str, params: dict) -> str:
        forced = params.get("language")
        if forced:
            return forced
        lowered = request.lower()
        if "c++" in lowered or "cpp" in lowered or "سي بلس" in lowered:
            return "cpp"
        return "python"

    def _title(self, request: str) -> str:
        return re.sub(r"\s+", " ", request.strip())[:70]

    def run(self, ctx: AgentContext) -> AgentOutcome:
        inject = ctx.params.get("inject", "none")
        seed = 1 if inject in {"wrong_sum", "always_wrong"} else 0
        values = ", ".join(str(v) for v in ARRAY)
        if ctx.language == "cpp":
            source = CPP_TEMPLATE.format(title=self._title(ctx.request), seed=seed, values=values)
            path = "src/main.cpp"
        else:
            source = PY_TEMPLATE.format(title=self._title(ctx.request), seed=seed, values=values)
            path = "src/main.py"

        written = ctx.workspace.write(path, source, self.agent_id, self.write_prefixes)
        contract = {"array": list(ARRAY), "expects": "طباعة عدد صحيح واحد يساوي مجموع عناصر المصفوفة",
                    "language": ctx.language}
        return AgentOutcome(
            agent_id=self.agent_id,
            ok=True,
            detail=f"كتب {path} ({written['bytes']} بايت)",
            data={"contract": contract, "author": self.agent_id, "path": path,
                  "inject": inject},
            files=[written],
        )
