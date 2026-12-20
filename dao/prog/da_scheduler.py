import datetime
import logging
import sys
import time
from subprocess import Popen, TimeoutExpired

from da_base import DaBase

# maximale looptijd in seconden van een geplande taak; een taak die
# blijft hangen (bijvoorbeeld op een verbinding die is weggevallen) wordt
# daarna gestopt, zodat de volgende geplande taken weer kunnen draaien
TASK_TIMEOUT = 10 * 60


class DaScheduler(DaBase):
    def __init__(self, file_name: str = None):
        super().__init__(file_name)
        self.active = self.config.scheduler.active
        self.offset_start = self.config.scheduler.offset or 0
        logging.info("Scheduler task offset: %s seconds", self.offset_start)
        self.scheduler_tasks = {
            entry.time: entry.action for entry in self.config.scheduler.schedule
        }

    def run_task_process(self, key_task):
        run_task = self.tasks[key_task]
        proc = Popen(run_task["cmd"])
        try:
            proc.wait(timeout=TASK_TIMEOUT)
        except TimeoutExpired:
            proc.kill()
            proc.wait()
            logging.error(
                f"Task {key_task} killed: still running after {TASK_TIMEOUT} sec"
            )
            return False
        if proc.returncode != 0 and proc.returncode is not None:
            print(f"Task {key_task} crashed with exit code {proc.returncode}")
            return False
        return True

    def scheduler(self):
        # if not (self.notification_entity is None) and self.notification_opstarten:
        #     self.set_value(self.notification_entity, "DAO scheduler gestart " +
        #                    datetime.datetime.now().strftime('%d-%m-%Y %H:%M:%S'))
        while True:
            t = datetime.datetime.now()
            next_min = t.replace(second=0, microsecond=0) + datetime.timedelta(
                minutes=1
            )
            start_at = next_min - datetime.timedelta(
                seconds=self.offset_start
            )
            wait_until = max(start_at, next_min) if start_at <= t else start_at
            time.sleep(max(0, (wait_until - t).total_seconds()))
            logging.debug(
                "Scheduler timing: now=%s, scheduled=%s, start_at=%s, wait_until=%s, early_seconds=%s",
                t.strftime("%Y-%m-%d %H:%M:%S"),
                next_min.strftime("%Y-%m-%d %H:%M:%S"),
                start_at.strftime("%Y-%m-%d %H:%M:%S"),
                wait_until.strftime("%Y-%m-%d %H:%M:%S"),
                self.offset_start,
            )
            if self.active:
                hour = next_min.hour
                minute = next_min.minute
                key0 = str(hour).zfill(2) + str(minute).zfill(2)
                # ieder uur in dezelfde minuut voorbeeld xx15
                key1 = "xx" + str(minute).zfill(2)
                # iedere minuut in een uur voorbeeld 02xx
                key2 = str(hour).zfill(2) + "xx"
                tasks = []
                for key in self.scheduler_tasks:
                    if key == key0 or key == key1 or key == key2:
                        tasks.append(self.scheduler_tasks[key])
                for task in tasks:
                    for key_task in self.tasks:
                        if self.tasks[key_task]["function"] == task:
                            try:
                                self.run_task_process(key_task)
                            except KeyboardInterrupt:
                                sys.exit()
                            except Exception as e:
                                print(e)
                                continue
                            break

            # Do not process the same scheduled minute again after an early start.
            time.sleep(max(0, (next_min - datetime.datetime.now()).total_seconds()))


def main():
    da_sched = DaScheduler("../data/options.json")
    da_sched.scheduler()


if __name__ == "__main__":
    main()
