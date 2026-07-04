from app.agent.tasks import TaskNode


class ToolScheduler:
    def schedule(self, tasks: list[TaskNode]) -> list[TaskNode]:
        completed: set[str] = set()
        ordered: list[TaskNode] = []
        remaining = tasks[:]

        while remaining:
            ready = [task for task in remaining if all(dep in completed for dep in task.depends_on)]
            if not ready:
                raise ValueError("Task graph contains a cycle or unresolved dependency")

            for task in ready:
                ordered.append(task)
                completed.add(task.id)
                remaining.remove(task)

        return ordered
