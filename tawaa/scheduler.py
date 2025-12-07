import time

class Scheduler:
    queue = []
    results = []
    last_taskid = 0

    def init(self):
        import threading
        from tawaa.shared import pipelines
        from tawaa.llama_pipeline import pipeline as llama_pipeline

        pipelines.append(llama_pipeline())

        threading.Thread(target=self.worker, daemon=True).start()

    def worker(self):
        from tawaa.shared import pipelines

        while True:
            time.sleep(0.1)
            if len(self.queue) > 0:
                task = self.queue.pop(0)
                
                for pipeline in pipelines:
                    if pipeline.can_do == task['task_type']:
                        res = pipeline.process(task)
                        #self.results.append((task['task_id'], 'result', res))
                        break
                else:
                    print(f"ERROR: Unknown task: {task}")
                    self.results.append(task['task_id'], 'result', f"Error: Unknown task {task['task_type']}.")

    # Use this to add a task, then use task_result() to get data from the pipeline
    def add_task(self, gen_data):
        self.last_taskid += 1
        task_id = self.last_taskid 
        gen_data["task_id"] = task_id
        self.queue.append(gen_data.copy())
        return task_id

    # Pipelines use this to add results
    def add_result(self, task_id, flag, product):
        self.results.append([task_id, flag, product])

    # Use the task_id from add_task() to wait for data
    def task_result(self, task_id):
        while True:
            if not self.results:
                time.sleep(0.1)
                continue

            matches = [res for res in self.results if res[0] == task_id]

            if matches:
                _task_id, flag, product = matches.pop(0)
                self.results.remove([_task_id, flag, product])
                break

        return (flag, product)

