import subprocess
import json
from typing import List, Optional


class Node:
    def __init__(self, question: str, answer: Optional[str] = None,
                 followups: Optional[List[str]] = None, parent=None):
        self.question = question
        self.answer = answer
        self.followups = followups or []
        self.parent = parent
        self.children: List[Node] = []

    def add_child(self, question: str):
        """Create a child node without answer yet"""
        child = Node(question, parent=self)
        self.children.append(child)
        return child

    def to_dict(self):
        return {
            "question": self.question,
            "answer": self.answer,
            "followups": self.followups,
            "children": [c.to_dict() for c in self.children]
        }

    @staticmethod
    def from_dict(data, parent=None):
        node = Node(
            question=data["question"],
            answer=data.get("answer"),
            followups=data.get("followups", []),
            parent=parent
        )
        for child_data in data.get("children", []):
            child = Node.from_dict(child_data, parent=node)
            node.children.append(child)
        return node


def ask_ollama(prompt: str, model="gpt-oss:20b") -> str:
    """Send prompt to Ollama (local model)"""
    result = subprocess.run(
        ["ollama", "run", model],
        input=prompt.encode("utf-8"),
        capture_output=True
    )
    return result.stdout.decode("utf-8")


def expand_node(node: Node, model="gpt-oss:20b") -> Node:
    """Fill in the node's answer and followups"""
    prompt = f"""
    You are a helpful assistant.
    Question: {node.question}

    Please provide:
    1. A clear answer to the question.
    2. Three useful follow-up questions related to this topic.

    Format:
    Answer: ...
    Follow-up questions:
    1. ...
    2. ...
    3. ...
    """
    response = ask_ollama(prompt, model=model)

    # crude parsing
    answer_part = ""
    followups = []
    if "Follow-up" in response:
        answer_part, followup_part = response.split("Follow-up", 1)
        answer_part = answer_part.replace("Answer:", "").strip()
        for line in followup_part.splitlines():
            if line.strip().startswith(tuple("123")):
                followups.append(line.split(".", 1)[-1].strip())
    else:
        answer_part = response.strip()

    node.answer = answer_part
    node.followups = followups
    return node


def save_tree(root: Node, filename="question_tree.json"):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(root.to_dict(), f, indent=2, ensure_ascii=False)


def load_tree(filename="question_tree.json") -> Node:
    with open(filename, "r", encoding="utf-8") as f:
        data = json.load(f)
    return Node.from_dict(data)


# ----------------------------
# Example interactive session
# ----------------------------
if __name__ == "__main__":
    root = Node("What is artificial intelligence?")
    expand_node(root)

    print("Q:", root.question)
    print("A:", root.answer)
    print("Follow-ups:", root.followups)

    # Expand first follow-up
    # if root.followups:
    #     child = root.add_child(root.followups[0])
    #     expand_node(child)
    #     print("\nBranch into:", child.question)
    #     print("A:", child.answer)
    #     print("Follow-ups:", child.followups)

    # Expand ALL follow-ups immediately
    for fq in root.followups:
        child = root.add_child(fq)
        expand_node(child)
        print("\nQ:", child.question)
        print("A:", child.answer)
        print("Follow-ups:", child.followups)
    # Save tree
    save_tree(root, "question_tree.json")
    print("\n✅ Tree saved to question_tree.json")
