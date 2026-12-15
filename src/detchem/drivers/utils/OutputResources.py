import os

from detchem.lib.parse_csv import ParseCSVParams, ParseCSVParamsWithPath, parse_csv, IParsedCSV

class OutputResources:
    def __init__(self, cwd:str):
        self._cwd: str = cwd
        self._cache: dict[str, IParsedCSV] = {} # Cache for already loaded files

    def _load_csv(self, key: str, parse_csv_args: ParseCSVParamsWithPath) -> IParsedCSV:
        """
        Load a csvm by calling parse_csv with the resource_definition[key] as arguments.
        Automatically caches the results.
        :param key:
        :return: IParsedCSV
        """
        if key not in self._cache:
            self._cache[key] = parse_csv(**parse_csv_args)

        return self._cache[key]

    def _add_path_csv_definition(self, file_name: str, parse_csv_params: ParseCSVParams) -> ParseCSVParamsWithPath:
        """
        Add the file path to the parse_csv_params and return a new ParseCSVParamsWithPath object.
        :param file_name: The name of the file to add the path to.
        :param parse_csv_params: The ParseCSVParams object to add the path to.
        :return: A new ParseCSVParamsWithPath object with the file path added.
        """
        file_path = os.path.join(self._cwd, file_name)
        return ParseCSVParamsWithPath(file_path=file_path, **parse_csv_params)

    def __repr__(self) -> str:
        # TODO: _resource_defintiions no longer exists
        return f"{self.__class__.__name__}(available={list(self._resource_definitions.keys())})"

class Logs:
    def __init__(self, stdout_path: str, stderr_path: str):
        self._stdout_path = stdout_path
        self._stderr_path = stderr_path

        self._cache: dict[str,str] = {}
        self._stdout_cache_key = 'stdout'
        self._stderr_cache_key = 'stderr'

    @property
    def stdout(self) -> str:
        if self._stdout_cache_key not in self._cache:
            with open(self._stdout_path, "r", encoding="utf-8", errors="replace") as f:
                self._cache[self._stdout_cache_key] = f.read()
        return self._cache[self._stdout_cache_key]

    @property
    def stderr(self) -> str:
        if self._stderr_cache_key not in self._cache:
            with open(self._stderr_path, "r", encoding="utf-8", errors="replace") as f:
                self._cache[self._stderr_cache_key] = f.read()
        return self._cache[self._stderr_cache_key]

    def __repr__(self) -> str:
        available = [k for k, p in [("stdout", self._stdout_path), ("stderr", self._stderr_path)] if p]
        return f"Logs(configured={available})"


if __name__ == "__main__":
    logs: Logs = Logs()
    a = logs.stderr
    b = logs.stdout