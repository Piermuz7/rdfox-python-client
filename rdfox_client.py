import requests


class RDFoxClient:
    """
    A client for interacting with an RDFox REST endpoint.

    Args:
        base_url: Base URL of the RDFox server, e.g. "http://localhost:12110".
        data_store: Name of the data store to operate on.
    """

    def __init__(self, base_url: str, data_store: str):
        self.base_url = base_url.rstrip("/")
        self.data_store = data_store

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ds_url(self, path: str = "") -> str:
        return f"{self.base_url}/datastores/{self.data_store}{path}"

    @staticmethod
    def _check(response: requests.Response, message: str) -> requests.Response:
        if not response.ok:
            raise RuntimeError(
                f"{message}\nHTTP {response.status_code}: {response.text}"
            )
        return response

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def create_data_store(self) -> None:
        """Create the data store. Raises if the store already exists."""
        response = requests.post(self._ds_url())
        self._check(response, f"Failed to create data store '{self.data_store}'.")

    def import_data(self, turtle_data: str) -> None:
        """
        Import Turtle-formatted RDF data into the data store.
        Also imports any prefix declarations present in the data.

        Args:
            turtle_data: A string containing RDF triples in Turtle format.
        """
        response = requests.patch(
            self._ds_url("/content"),
            params={"operation": "add-content-update-prefixes"},
            headers={"Content-Type": "text/turtle"},
            data=turtle_data.encode("utf-8"),
        )
        self._check(response, "Failed to import data.")

    def run_query(
        self,
        sparql: str,
        accept: str = "application/sparql-results+json",
    ) -> requests.Response:
        """
        Execute a SPARQL SELECT or ASK query.

        Args:
            sparql:  SPARQL query string.
            accept:  Desired response content-type. Defaults to JSON results.

        Returns:
            The raw requests.Response. Use .json(), .text, etc. as needed.
        """
        response = requests.get(
            self._ds_url("/sparql"),
            params={"query": sparql},
            headers={"Accept": accept},
        )
        return self._check(response, "Failed to run query.")

    def insert_data_via_sparql(self, sparql_update: str) -> None:
        """
        Execute a SPARQL INSERT (or any SPARQL update) against the data store.

        Args:
            sparql_update: A SPARQL update string, e.g.
                           "INSERT { ?x :p ?y } WHERE { ?y :p ?x }"
        """
        response = requests.post(
            self._ds_url("/sparql"),
            data={"update": sparql_update},
        )
        self._check(response, "Failed to execute SPARQL update.")

    def add_rules(self, datalog_rules: str) -> None:
        """
        Add Datalog reasoning rules to the data store.
        RDFox will immediately materialise any new derived facts.

        Args:
            datalog_rules: One or more Datalog rules as a string, e.g.
                           "[?p, :hasChild, ?c] :- [?c, :hasParent, ?p] ."
        """
        response = requests.post(
            self._ds_url("/content"),
            headers={"Content-Type": "application/x.datalog"},
            data=datalog_rules.encode("utf-8"),
        )
        self._check(response, "Failed to add rules.")

    def delete_facts(self, datalog_facts: str) -> None:
        """
        Delete explicit facts from the data store using Datalog fact syntax.
        Derived facts that depended on the deleted facts are also retracted.

        Args:
            datalog_facts: Facts to delete in Datalog notation, e.g.
                           "[:stewie, :hasParent, :lois] ."
        """
        response = requests.patch(
            self._ds_url("/content"),
            params={"operation": "delete-content"},
            data=datalog_facts.encode("utf-8"),
        )
        self._check(response, "Failed to delete facts.")
