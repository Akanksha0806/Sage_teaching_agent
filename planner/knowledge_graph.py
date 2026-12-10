"""
Knowledge Graph & Concept Dependency Engine.
Manages DAG of concepts, prerequisite resolution, topological ordering,
and gap extraction based on learner context and diagnostic results.
"""

from typing import Any, List, Dict, Set, Optional, Tuple
from .models import ConceptNode, DiagnosticResult, LearnerProfile

class ConceptKnowledgeGraph:
    def __init__(self, concepts: Optional[List[ConceptNode]] = None):
        self.nodes: Dict[str, ConceptNode] = {}
        if concepts:
            for c in concepts:
                self.add_concept(c)

    def add_concept(self, concept: ConceptNode) -> None:
        self.nodes[concept.concept_id] = concept

    def get_concept(self, concept_id: str) -> Optional[ConceptNode]:
        return self.nodes.get(concept_id)

    def validate_dag(self) -> bool:
        """Check if concept dependencies form a valid DAG (no cycles)."""
        visited: Dict[str, int] = {} # 0: unvisited, 1: visiting, 2: visited

        def dfs(node_id: str) -> bool:
            visited[node_id] = 1
            node = self.nodes.get(node_id)
            if node:
                for prereq in node.prerequisites:
                    if prereq not in self.nodes:
                        continue
                    if visited.get(prereq, 0) == 1:
                        return False # Cycle detected
                    if visited.get(prereq, 0) == 0:
                        if not dfs(prereq):
                            return False
            visited[node_id] = 2
            return True

        for concept_id in self.nodes:
            if visited.get(concept_id, 0) == 0:
                if not dfs(concept_id):
                    return False
        return True

    def get_all_ancestor_prerequisites(self, concept_id: str) -> Set[str]:
        """Recursively get all required prerequisites for a concept."""
        ancestors: Set[str] = set()

        def collect(cid: str):
            node = self.nodes.get(cid)
            if not node:
                return
            for prereq_id in node.prerequisites:
                if prereq_id not in ancestors:
                    ancestors.add(prereq_id)
                    collect(prereq_id)

        collect(concept_id)
        return ancestors

    def get_topological_order(self, target_concept_ids: List[str]) -> List[ConceptNode]:
        """
        Extract a topologically sorted sequence of ConceptNodes required to reach the target concept_ids,
        ensuring all prerequisites are placed strictly before dependent concepts.
        """
        required_ids: Set[str] = set(target_concept_ids)
        for t_id in target_concept_ids:
            required_ids.update(self.get_all_ancestor_prerequisites(t_id))

        # Kahn's Algorithm / In-degree BFS approach for topological sort
        in_degree: Dict[str, int] = {cid: 0 for cid in required_ids}
        adj_list: Dict[str, List[str]] = {cid: [] for cid in required_ids}

        for cid in required_ids:
            node = self.nodes.get(cid)
            if node:
                for prereq in node.prerequisites:
                    if prereq in required_ids:
                        adj_list[prereq].append(cid)
                        in_degree[cid] += 1

        queue: List[str] = [cid for cid in required_ids if in_degree[cid] == 0]
        # Sort queue by difficulty / core foundation to make initial node selection logical
        queue.sort(key=lambda x: (
            not self.nodes[x].is_core_foundation,
            self.nodes[x].difficulty_level,
            x
        ))

        sorted_nodes: List[ConceptNode] = []
        while queue:
            curr_id = queue.pop(0)
            if curr_id in self.nodes:
                sorted_nodes.append(self.nodes[curr_id])

            for neighbor in adj_list.get(curr_id, []):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return sorted_nodes

    def identify_gaps(
        self,
        target_concept_ids: List[str],
        learner_profile: LearnerProfile,
        diagnostic_result: Optional[DiagnosticResult] = None
    ) -> Dict[str, Any]:
        """
        Identify missing prerequisites, weak concepts, and mastered concepts
        by comparing required DAG concepts against prior knowledge & diagnostic data.
        """
        topo_sequence = self.get_topological_order(target_concept_ids)

        gaps: List[ConceptNode] = []
        weak_concepts: List[ConceptNode] = []
        mastered_concepts: List[ConceptNode] = []
        needs_review: List[ConceptNode] = []

        prior_k = learner_profile.prior_knowledge
        diag_concepts = diagnostic_result.assessed_concepts if diagnostic_result else {}

        for concept in topo_sequence:
            cid = concept.concept_id
            target_thresh = concept.default_target_mastery

            # Determine existing mastery score
            score = 0.0
            confidence = 1.0

            if cid in diag_concepts:
                diag = diag_concepts[cid]
                score = diag.score
                confidence = diag.confidence
            elif cid in prior_k:
                score = prior_k[cid]

            effective_mastery = score * confidence

            if effective_mastery >= target_thresh:
                mastered_concepts.append(concept)
            elif effective_mastery >= 0.50:
                weak_concepts.append(concept)
            elif score > 0.0:
                needs_review.append(concept)
            else:
                gaps.append(concept)

        return {
            "all_required_nodes": topo_sequence,
            "mastered_concepts": mastered_concepts,
            "weak_concepts": weak_concepts,
            "needs_review": needs_review,
            "gaps": gaps,
        }

def get_default_ai_ml_curriculum_graph() -> ConceptKnowledgeGraph:
    """Pre-populated standard domain graph for testing & demo (AI & ML / Software Dev domain)."""
    graph = ConceptKnowledgeGraph()

    concepts = [
        ConceptNode(
            concept_id="python_basics",
            title="Python Fundamentals & Data Structures",
            description="Variables, loops, data structures, functions, and control flow in Python.",
            domain="Software Engineering",
            prerequisites=[],
            difficulty_level=1,
            bloom_taxonomy_level="Remember",
            default_target_mastery=0.90,
            estimated_minutes=45,
            is_core_foundation=True
        ),
        ConceptNode(
            concept_id="math_linear_algebra",
            title="Linear Algebra & Vector Calculus Basics",
            description="Vectors, matrices, matrix multiplication, derivatives, and gradients.",
            domain="Mathematics",
            prerequisites=[],
            difficulty_level=2,
            bloom_taxonomy_level="Understand",
            default_target_mastery=0.85,
            estimated_minutes=60,
            is_core_foundation=True
        ),
        ConceptNode(
            concept_id="data_manipulation_numpy_pandas",
            title="Data Manipulation with NumPy & Pandas",
            description="Array ops, DataFrame cleaning, aggregation, indexing, and vectorization.",
            domain="Data Science",
            prerequisites=["python_basics"],
            difficulty_level=2,
            bloom_taxonomy_level="Apply",
            default_target_mastery=0.85,
            estimated_minutes=50,
            is_core_foundation=False
        ),
        ConceptNode(
            concept_id="supervised_learning_foundations",
            title="Supervised Learning Foundations & Regression",
            description="Linear regression, loss functions, gradient descent, train/test split.",
            domain="Machine Learning",
            prerequisites=["python_basics", "math_linear_algebra", "data_manipulation_numpy_pandas"],
            difficulty_level=3,
            bloom_taxonomy_level="Apply",
            default_target_mastery=0.85,
            estimated_minutes=60,
            is_core_foundation=False
        ),
        ConceptNode(
            concept_id="classification_eval_metrics",
            title="Classification Models & Evaluation Metrics",
            description="Logistic regression, decision trees, precision, recall, F1, ROC-AUC.",
            domain="Machine Learning",
            prerequisites=["supervised_learning_foundations"],
            difficulty_level=3,
            bloom_taxonomy_level="Analyze",
            default_target_mastery=0.85,
            estimated_minutes=60,
            is_core_foundation=False
        ),
        ConceptNode(
            concept_id="deep_learning_neural_nets",
            title="Deep Learning & Neural Network Architectures",
            description="Perceptrons, multi-layer neural networks, backpropagation, PyTorch/TensorFlow.",
            domain="Deep Learning",
            prerequisites=["classification_eval_metrics"],
            difficulty_level=4,
            bloom_taxonomy_level="Evaluate",
            default_target_mastery=0.80,
            estimated_minutes=90,
            is_core_foundation=False
        ),
        ConceptNode(
            concept_id="transformers_llms",
            title="Transformers & Large Language Models (LLMs)",
            description="Self-attention mechanism, transformer encoders/decoders, fine-tuning, RAG.",
            domain="Generative AI",
            prerequisites=["deep_learning_neural_nets"],
            difficulty_level=5,
            bloom_taxonomy_level="Create",
            default_target_mastery=0.80,
            estimated_minutes=120,
            is_core_foundation=False
        ),
    ]

    for c in concepts:
        graph.add_concept(c)

    return graph


def get_default_sage_curriculum_graph() -> ConceptKnowledgeGraph:
    """Unified SAGE domain graph covering both DSA and Python/AI-ML tracks."""
    graph = get_default_ai_ml_curriculum_graph()

    dsa_concepts = [
        ConceptNode(
            concept_id="arrays_and_complexity",
            title="Arrays, Recursion & Big-O Analysis",
            description="Contiguous memory indexing, recursion base cases, and asymptotic time/space complexity.",
            domain="Data Structures & Algorithms",
            prerequisites=[],
            difficulty_level=1,
            bloom_taxonomy_level="Remember",
            default_target_mastery=0.85,
            estimated_minutes=40,
            is_core_foundation=True,
        ),
        ConceptNode(
            concept_id="binary_search",
            title="Binary Search & Divide-and-Conquer",
            description="Logarithmic O(log n) search on sorted arrays, loop invariants, and boundary conditions.",
            domain="Data Structures & Algorithms",
            prerequisites=["arrays_and_complexity"],
            difficulty_level=2,
            bloom_taxonomy_level="Understand",
            default_target_mastery=0.85,
            estimated_minutes=45,
            is_core_foundation=True,
        ),
        ConceptNode(
            concept_id="binary_search_trees",
            title="Binary Search Trees (BST) & Traversals",
            description="BST ordering invariant (left < root < right), search, insertion, and in-order/pre-order/post-order traversals.",
            domain="Data Structures & Algorithms",
            prerequisites=["binary_search"],
            difficulty_level=3,
            bloom_taxonomy_level="Apply",
            default_target_mastery=0.85,
            estimated_minutes=60,
            is_core_foundation=False,
        ),
        ConceptNode(
            concept_id="bst_deletion",
            title="BST Deletion Cases & Successor Re-linking",
            description="Deleting leaf nodes, single-child nodes, and two-child nodes using in-order successor or predecessor.",
            domain="Data Structures & Algorithms",
            prerequisites=["binary_search_trees"],
            difficulty_level=4,
            bloom_taxonomy_level="Analyze",
            default_target_mastery=0.85,
            estimated_minutes=50,
            is_core_foundation=False,
        ),
        ConceptNode(
            concept_id="avl_balanced_trees",
            title="Self-Balancing AVL Trees & Rotations",
            description="Balance factors, height invariants, and LL/RR/LR/RL rotations to guarantee O(log n) operations.",
            domain="Data Structures & Algorithms",
            prerequisites=["bst_deletion"],
            difficulty_level=5,
            bloom_taxonomy_level="Evaluate",
            default_target_mastery=0.80,
            estimated_minutes=75,
            is_core_foundation=False,
        ),
    ]

    for c in dsa_concepts:
        graph.add_concept(c)

    return graph
