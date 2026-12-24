from typing import Literal
from mcp.server.fastmcp import FastMCP
import evidence,knowledge
server=FastMCP("Dwell investigator")

@server.tool()
def inspect_dwell(target:Literal["kind","openshift"])->dict:
    """Read Dwell Kubernetes status, events, recent logs and release history."""
    return evidence.evidence(target)

@server.tool()
def search_runbooks(question:str)->dict:
    """Search the Dwell incident reference collection with local embeddings."""
    return {"sources":knowledge.search(question)}

if __name__=="__main__":server.run(transport="stdio")
