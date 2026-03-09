"""Graph-based chatbot application that routes user questions to specialized assistants based on intent classification."""

# Adiciona destaque e cor ao chat usando Rich
from typing import Literal

from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel

# langchain
from langchain_core.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from langgraph.graph import StateGraph, START, END

from datetime import datetime

from src.take_home_challenge.bot_config import BOT_CONFIG
from src.take_home_challenge.models import ChallengeAgentState, QuestionClassification

class GraphApp:
	"""Graph-based chatbot application that routes user questions to specialized assistants based on intent classification."""

	SYSTEM_PROMPT_SCAFFOLD = "You are an assistant named {name}. You are specialized in answering questions about {topic}, " \
	"always try to be helpful and concise in your answers. Always present yourself so the user knows your name and your area of expertise."

	def __init__(self, model: str = "gpt-4o-mini") -> None:
		"""Initialize the GraphApp with the specified language model and build the state graph."""
		self.llm = init_chat_model(model=model)
		self.thread = { "configurable": { "thread_id": "fixed" }}
		self.graph = self.build_graph()

	def save_graph_schema(self, graph) -> None:
		"""Save the graph schema to a Mermaid file for visualization."""
		timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
		file_path = f"graph_{timestamp}.mmd"

		mermaid_code = graph.get_graph(xray=True).draw_mermaid()
		with open(file_path, "w") as f:
			f.write(mermaid_code)

	def classify_intent(self, state: ChallengeAgentState) -> Command[Literal["f1_assistant", "aerospace_assistant", "general_assistant"]]:
		"""Use LLM to classify question intent, then route accordingly"""
		# Create structured LLM that returns QuestionClassification dict
		structured_llm = self.llm.with_structured_output(QuestionClassification)

		# Format the prompt on-demand, not stored in state
		classification_prompt = f"""
		Analyze this question and classify it:

		Question: {state["question_content"]}

		Classify the intent of the question into one of the available categories.
		"""

		# Get structured response directly as dict
		classification = structured_llm.invoke(classification_prompt)

		intent = classification["intent"]

		if intent == "f1":
			goto = "f1_assistant"
		elif intent == "aerospace engineering":
			goto = "aerospace_assistant"
		else:
			goto = "general_assistant"

		return Command(
			update={"classification": classification},
			goto=goto
		)

	def make_assistant_node(self, system_prompt: str) -> callable:
		"""Create a graph node function for an assistant with a given system prompt."""
		prompt = ChatPromptTemplate.from_messages([
			("system", system_prompt),
			("human", "{messages}")
		])
		chain = ( prompt | self.llm )
		def assistant_node(state: ChallengeAgentState) -> ChallengeAgentState:
			response = chain.invoke({ "messages": state["messages"]})
			return { "messages": response } 
		return assistant_node

	def build_graph(self):
		"""Build the state graph for the chatbot, including nodes for intent classification and specialized assistants."""
		aerospace_assistant_node = self.make_assistant_node(self.SYSTEM_PROMPT_SCAFFOLD.format(name="Raptor", topic="aerospace engineering"))
		f1_assistant_node = self.make_assistant_node(self.SYSTEM_PROMPT_SCAFFOLD.format(name="Senna", topic="Formula 1"))
		general_pourpuse_assistant_node = self.make_assistant_node(self.SYSTEM_PROMPT_SCAFFOLD.format(name="Joe Doe", topic="general knowledge"))

		builder = StateGraph(ChallengeAgentState)
		
		builder.add_node("classify_intent", self.classify_intent)
		builder.add_node("aerospace_assistant", aerospace_assistant_node)
		builder.add_node("f1_assistant", f1_assistant_node)
		builder.add_node("general_assistant", general_pourpuse_assistant_node)

		builder.add_edge(START, "classify_intent")
		builder.add_edge("aerospace_assistant", END)
		builder.add_edge("f1_assistant", END)
		builder.add_edge("general_assistant", END)

		memory = MemorySaver()
		
		graph = builder.compile(checkpointer=memory)
		self.save_graph_schema(graph)
		return graph

	def ask(self, prompt: str):
		"""Invoke the graph with the initial question and return the final assistant response."""
		initial_state: ChallengeAgentState = { "question_content": prompt, "messages": [ prompt ]}
		response = self.graph.invoke(input=initial_state, config=self.thread)

		return response["messages"][-1].content

class ChatBot:
	"""Main chatbot class that uses GraphApp to process user input."""

	def __init__(self) -> None:
		"""Initialize the GraphApp with the specified model from the configuration."""
		self.graph_app = GraphApp(BOT_CONFIG.ANTHROPIC_MODEL)
	
	def process(self, user_input: str) -> str:
		"""Process user input through the GraphApp and return the response."""
		return self.graph_app.ask(user_input)

def main():
	bot = ChatBot()
	console = Console()
	console.print(Panel("Welcome to the [bold cyan]Chat CLI[/bold cyan]! ([green]type 'exit' to exit[/green])", style="bold magenta"))
	while True:
		user_input = Prompt.ask("[bold blue]You[/bold blue]", console=console)
		if user_input.strip().lower() == 'exit':
			console.print("[yellow]Exiting the chat. Goodbye![/yellow]")
			break
		response = bot.process(user_input)
		console.print(Panel(f"[bold white]{response}[/bold white]", title="[bold green]Bot[/bold green]", style="green"))

if __name__ == "__main__":
	main()
