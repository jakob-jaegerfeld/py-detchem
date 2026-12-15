import os
from typing import List
from concurrent.futures import ProcessPoolExecutor, as_completed
import time

from detchem.DETCHEM_GLOBALS import MAX_WORKERS, STDERR_FILE_NAME, STDOUT_FILE_NAME
from detchem.custom_types import SimulationResult, SimulationStatus
from detchem.drivers.DetchemDriver import DetchemDriver, RunDriverArgs
from detchem.drivers.utils.OutputResources import Logs


def _run_single_driver(driver: DetchemDriver, run_driver_args: RunDriverArgs | None = None) -> DetchemDriver:
    """Helper function at module level so it can be pickled by ProcessPoolExecutor."""
    try:
        driver.run(**run_driver_args if run_driver_args else {})
    except Exception as e:
        unknown_error_result = SimulationResult(
            success=False,
            status=SimulationStatus.CRASH,
            directory=driver.cwd if driver.cwd else "",
            logs=Logs(
                os.path.join(driver.cwd, STDOUT_FILE_NAME) if driver.cwd else "",
                os.path.join(driver.cwd, STDERR_FILE_NAME) if driver.cwd else "",
            ),
            error_message=f"Unexpected Error while running driver: {str(e)}",
        )
        driver.result = unknown_error_result

    return driver

def run_multiple(drivers: List[DetchemDriver], max_cores: int = MAX_WORKERS, run_driver_args: None | RunDriverArgs = None) -> List[SimulationResult | None]:
    """
    Run multiple DetchemDriver instances in parallel using a process pool.
    Each driver will be executed in its own process, allowing for concurrent execution.
    """
    total_drivers = len(drivers)

    # Map each future back to its original index so we can preserve the original order later
    future_to_index = {}

    with ProcessPoolExecutor(max_workers=max_cores) as executor:
        for i, driver in enumerate(drivers):
            future = executor.submit(_run_single_driver, driver, run_driver_args)
            future_to_index[future] = i

        updated_drivers = [None] * total_drivers
        completed_count = 0

        # as_completed yields futures as they finish
        for future in as_completed(future_to_index):
            completed_count += 1
            original_index = future_to_index[future]

            try:
                updated_driver = future.result()
                updated_drivers[original_index] = updated_driver
            except Exception as e:
                # Fallback if something went wrong at the future level
                updated_driver = drivers[original_index]
                updated_drivers[original_index] = updated_driver

            # Print the current progress
            if run_driver_args is None or run_driver_args.get("hide_logs") is not True:
                print(f"[{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())}]: {completed_count}/{total_drivers} completed")

    # Update original drivers' states (keeping your original logic)
    for original_driver, updated_driver in zip(drivers, updated_drivers):
        if updated_driver:
            original_driver.__dict__.update(updated_driver.__dict__)

    return [driver.result if driver else None for driver in updated_drivers]
