"""
Generate visual diagram of the parallel dairy agent graph
Run this to see a visual representation of all parallelization patterns
"""

from src.agents.dairy_agent.graph_parallel import parallel_graph

# Print Mermaid diagram (can be visualized in many tools)
print("=== Parallel Dairy Agent Graph (Mermaid) ===\n")
print(parallel_graph.get_graph().draw_mermaid())

print("\n" + "=" * 70)
print("\n💡 To visualize this diagram:")
print("   1. Copy the Mermaid code above")
print("   2. Visit https://mermaid.live")
print("   3. Paste the code to see the visual graph")
print("\n   Or use the IPython/Jupyter method:")
print("   >>> from IPython.display import Image, display")
print("   >>> display(Image(parallel_graph.get_graph().draw_mermaid_png()))")
print("\n" + "=" * 70)
