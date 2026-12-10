"""Configurable LLM provider with Gemini, OpenAI-compatible, and offline mock fallback."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from active_recall.llm import BaseLLMClient, GeminiLLMClient, OpenAILLMClient


# Curated multi-domain question bank for deterministic offline mock mode
OFFLINE_QUESTION_BANK: Dict[str, List[Dict[str, Any]]] = {
    "arrays_and_complexity": [
        {
            "prompt": "Why does accessing an element by index in a contiguous array take O(1) time regardless of array size?",
            "question_type": "multiple_choice",
            "difficulty": "beginner",
            "target_concept": "arrays_and_complexity",
            "targeted_gap": "Confusing linear search time with direct memory-offset indexing",
            "options": [
                "The memory address is computed directly as base_address + index * element_size.",
                "Arrays maintain an internal hash table mapping every index to its pointer.",
                "The CPU caches the entire array inside L1 registers automatically.",
                "Arrays are always sorted, allowing binary search in constant time.",
            ],
            "correct_answer": "The memory address is computed directly as base_address + index * element_size.",
            "explanation": "Contiguous allocation allows random access via simple pointer arithmetic in constant O(1) time.",
            "evaluation_rubric": [
                "1.0: Identifies direct address arithmetic using base address and element size.",
                "0.0: Confuses indexing with searching or hashing.",
            ],
            "hints": [
                "Think about how elements are laid out in memory when allocated contiguously.",
                "How do you compute the byte offset of element i from the start of the array?",
            ],
        },
        {
            "prompt": "Explain why a recursive function without a reachable base case causes a stack overflow, and state its space complexity for n nested calls.",
            "question_type": "open_ended",
            "difficulty": "intermediate",
            "target_concept": "arrays_and_complexity",
            "targeted_gap": "Overlooking call-stack memory overhead in recursion",
            "options": None,
            "correct_answer": "Each recursive call pushes a new stack frame onto the call stack; without a base case, frames accumulate until stack memory is exhausted. For depth n, recursion takes O(n) auxiliary space.",
            "explanation": "Every active invocation stores parameters, local variables, and return address on the call stack.",
            "evaluation_rubric": [
                "1.0: Explains call stack frame accumulation and identifies O(n) space complexity.",
                "0.5: Mentions infinite calls or stack overflow without explaining stack frames or O(n) space.",
            ],
            "hints": [
                "Where does the runtime store local variables and return addresses for each active function call?",
                "If n calls are active simultaneously before returning, how much stack space is used?",
            ],
        },
    ],
    "binary_search": [
        {
            "prompt": "What precondition must hold on an array before applying standard Binary Search, and what is its worst-case time complexity?",
            "question_type": "multiple_choice",
            "difficulty": "beginner",
            "target_concept": "binary_search",
            "targeted_gap": "Applying binary search to unsorted inputs or misstating complexity",
            "options": [
                "The array must be sorted; worst-case time complexity is O(log n).",
                "The array must contain unique elements; worst-case time complexity is O(n).",
                "The array must be linked-list backed; worst-case time complexity is O(log n).",
                "No precondition is required; worst-case time complexity is O(1).",
            ],
            "correct_answer": "The array must be sorted; worst-case time complexity is O(log n).",
            "explanation": "Binary search halves the search interval each step only because sorted order guarantees which half can contain the target.",
            "evaluation_rubric": [
                "1.0: States sorted precondition and O(log n) worst-case complexity.",
                "0.0: Misses sorted order or states wrong complexity.",
            ],
            "hints": [
                "How can you safely discard half of the elements after inspecting only the middle element?",
                "Each comparison cuts the remaining search space by a factor of 2.",
            ],
        },
        {
            "prompt": "Why is `mid = left + (right - left) // 2` preferred over `(left + right) // 2` in fixed-width integer languages, and what happens if you update `left = mid` instead of `left = mid + 1`?",
            "question_type": "open_ended",
            "difficulty": "intermediate",
            "target_concept": "binary_search",
            "targeted_gap": "Off-by-one infinite loops and integer overflow in binary search boundaries",
            "options": None,
            "correct_answer": "`left + (right - left) // 2` avoids integer overflow when `left + right` exceeds the max integer bound. Setting `left = mid` when `mid` floors down can cause an infinite loop on a 2-element range where `mid == left`.",
            "explanation": "Careful midpoint and boundary updates ensure the search interval strictly shrinks every iteration.",
            "evaluation_rubric": [
                "1.0: Explains overflow prevention AND infinite-loop risk when search interval fails to shrink.",
                "0.5: Explains one of overflow or infinite loop accurately.",
            ],
            "hints": [
                "Check what happens when left = 4 and right = 5 with integer division.",
                "Consider both arithmetic overflow and whether the interval size strictly decreases.",
            ],
        },
    ],
    "binary_search_trees": [
        {
            "prompt": "Which traversal of a valid Binary Search Tree always visits node keys in non-decreasing sorted order?",
            "question_type": "multiple_choice",
            "difficulty": "beginner",
            "target_concept": "binary_search_trees",
            "targeted_gap": "Confusing pre-order, in-order, and post-order traversal outputs",
            "options": [
                "In-order traversal (Left -> Root -> Right)",
                "Pre-order traversal (Root -> Left -> Right)",
                "Post-order traversal (Left -> Right -> Root)",
                "Level-order traversal (Breadth-First)",
            ],
            "correct_answer": "In-order traversal (Left -> Root -> Right)",
            "explanation": "Because all keys in the left subtree are <= root <= keys in the right subtree, visiting Left, then Root, then Right yields sorted order.",
            "evaluation_rubric": [
                "1.0: Selects In-order traversal.",
                "0.0: Confuses traversal orders.",
            ],
            "hints": [
                "In a BST, where do smaller keys live relative to the root?",
                "Think about visiting smaller keys first, then the current node, then larger keys.",
            ],
        },
        {
            "prompt": "Why can searching a Binary Search Tree degrade from O(log n) to O(n) time, and what shape causes this worst case?",
            "question_type": "open_ended",
            "difficulty": "intermediate",
            "target_concept": "binary_search_trees",
            "targeted_gap": "Assuming every BST is automatically balanced",
            "options": None,
            "correct_answer": "If keys are inserted in sorted or reverse-sorted order, the BST becomes skewed like a linked list of height n, making search traverse up to n nodes in O(n) time.",
            "explanation": "BST lookup time depends on tree height h; without balancing, h can be n - 1.",
            "evaluation_rubric": [
                "1.0: Identifies skewed/degenerate tree shape (e.g. from sorted insertion) leading to height O(n).",
                "0.5: Mentions worst case is O(n) without explaining tree skewness.",
            ],
            "hints": [
                "Trace inserting 1, 2, 3, 4, 5 sequentially into an empty BST.",
                "How does tree height relate to lookup time?",
            ],
        },
    ],
    "bst_deletion": [
        {
            "prompt": "In Binary Search Tree deletion, how do you handle deleting a node that has TWO children while preserving the BST invariant?",
            "question_type": "open_ended",
            "difficulty": "intermediate",
            "target_concept": "bst_deletion",
            "targeted_gap": "In-order successor identification and pointer re-linking after replacement",
            "options": None,
            "correct_answer": "Find the node's in-order successor (minimum node in its right subtree) or in-order predecessor (maximum in left subtree), copy its value into the target node, and recursively delete that successor/predecessor node (which has at most one child) while re-linking its child to its parent.",
            "explanation": "The in-order successor is strictly larger than all left-subtree keys and smaller than all remaining right-subtree keys, and cannot have a left child.",
            "evaluation_rubric": [
                "1.0: Explains replacing with in-order successor (or predecessor) AND deleting/re-linking the successor node (which has at most one child).",
                "0.6: Identifies in-order successor replacement but omits re-linking its right subtree or deleting the duplicate.",
            ],
            "hints": [
                "Which value in the right subtree is closest to the node being deleted?",
                "Once you copy the in-order successor's key, how many children can that successor node have?",
            ],
        },
        {
            "prompt": "True or False: The in-order successor of a node with two children in a BST can itself have two children.",
            "question_type": "true_false",
            "difficulty": "intermediate",
            "target_concept": "bst_deletion",
            "targeted_gap": "Misunderstanding why the leftmost node of the right subtree has no left child",
            "options": None,
            "correct_answer": "False",
            "explanation": "The in-order successor is the leftmost node in the right subtree, so its left pointer must be null; it can have at most one child (a right child).",
            "evaluation_rubric": [
                "1.0: Answers False because the leftmost node in the right subtree has no left child.",
                "0.0: Answers True.",
            ],
            "hints": [
                "How do you locate the minimum node in the right subtree?",
                "If that node had a left child, would it really be the minimum?",
            ],
        },
    ],
    "avl_balanced_trees": [
        {
            "prompt": "In an AVL tree, what is the balance factor invariant for every node, and which rotation fixes a Left-Right (LR) imbalance?",
            "question_type": "multiple_choice",
            "difficulty": "advanced",
            "target_concept": "avl_balanced_trees",
            "targeted_gap": "Confusing single rotations with double LR/RL rotations",
            "options": [
                "Balance factor in {-1, 0, 1}; fix LR imbalance with a Left rotation on the left child followed by a Right rotation on the node.",
                "Balance factor in {-2, 0, 2}; fix LR imbalance with a single Right rotation.",
                "Balance factor must be 0 everywhere; fix LR imbalance with a Right rotation then Left rotation.",
                "Balance factor in {-1, 0, 1}; fix LR imbalance with a single Left rotation on the root.",
            ],
            "correct_answer": "Balance factor in {-1, 0, 1}; fix LR imbalance with a Left rotation on the left child followed by a Right rotation on the node.",
            "explanation": "LR imbalance requires a double rotation: first rotate the left child left to convert to an LL shape, then rotate the unbalanced ancestor right.",
            "evaluation_rubric": [
                "1.0: Identifies {-1, 0, 1} invariant and Left-then-Right double rotation.",
                "0.0: Selects wrong balance range or single rotation.",
            ],
            "hints": [
                "Recall that |height(left) - height(right)| <= 1 for AVL trees.",
                "To fix a zig-zag (Left-Right) shape, first straighten it into Left-Left.",
            ],
        },
    ],
    "python_basics": [
        {
            "prompt": "What is a key difference between a Python `list` and a `tuple`, and why can a tuple (of immutables) serve as a dictionary key while a list cannot?",
            "question_type": "open_ended",
            "difficulty": "beginner",
            "target_concept": "python_basics",
            "targeted_gap": "Confusing mutability with hashability in Python data structures",
            "options": None,
            "correct_answer": "Lists are mutable and unhashable, whereas tuples are immutable and hashable (when their elements are hashable). Dictionary keys must be hashable so their hash value stays constant after insertion.",
            "explanation": "Mutating a key after insertion would break hash-table bucket lookup.",
            "evaluation_rubric": [
                "1.0: Distinguishes list mutability vs tuple immutability and connects immutability to hashability for dict keys.",
                "0.5: Mentions mutable vs immutable without explaining hashing/dict lookup.",
            ],
            "hints": [
                "Think about whether you can append or reassign elements in each type.",
                "What property does a dictionary require of every key to place it in a hash bucket?",
            ],
        },
        {
            "prompt": "What is the average-case time complexity of checking membership (`x in collection`) in a Python `set` vs a `list` of size n?",
            "question_type": "multiple_choice",
            "difficulty": "beginner",
            "target_concept": "python_basics",
            "targeted_gap": "Ignoring hash-table vs linear-scan lookup costs",
            "options": [
                "O(1) for a set and O(n) for a list",
                "O(log n) for a set and O(1) for a list",
                "O(n) for both a set and a list",
                "O(1) for both a set and a list",
            ],
            "correct_answer": "O(1) for a set and O(n) for a list",
            "explanation": "Python sets use hash tables for O(1) average membership checks, while lists scan sequentially in O(n).",
            "evaluation_rubric": [
                "1.0: Identifies O(1) for set and O(n) for list.",
                "0.0: Confuses set hashing with linear or binary search.",
            ],
            "hints": [
                "How does a Python set store its elements internally?",
                "For an unsorted list, how many elements might Python have to inspect?",
            ],
        },
    ],
    "math_linear_algebra": [
        {
            "prompt": "What does the gradient vector ∇f(w) represent in optimization, and why does gradient descent update weights in the direction of -∇f(w)?",
            "question_type": "open_ended",
            "difficulty": "intermediate",
            "target_concept": "math_linear_algebra",
            "targeted_gap": "Sign confusion in steepest ascent vs steepest descent",
            "options": None,
            "correct_answer": "The gradient ∇f(w) points in the direction of steepest increase of f. To minimize a loss function, gradient descent steps in the opposite direction (-∇f(w)), which is the direction of steepest decrease.",
            "explanation": "Negating the gradient moves parameters downhill on the loss surface.",
            "evaluation_rubric": [
                "1.0: States gradient points in steepest ascent and negative gradient gives steepest descent to minimize loss.",
                "0.5: Mentions derivatives/slope without explaining direction of increase vs minimization.",
            ],
            "hints": [
                "Does the positive derivative tell you which way a function increases or decreases?",
                "If our objective is to minimize loss, should we move uphill or downhill?",
            ],
        },
    ],
    "data_manipulation_numpy_pandas": [
        {
            "prompt": "Why is NumPy vectorization typically orders of magnitude faster than a pure Python `for` loop over lists?",
            "question_type": "multiple_choice",
            "difficulty": "intermediate",
            "target_concept": "data_manipulation_numpy_pandas",
            "targeted_gap": "Not understanding typed contiguous C loops vs Python bytecode dispatch",
            "options": [
                "NumPy executes compiled C/SIMD loops over homogeneous, contiguous typed memory without per-element Python type checking.",
                "NumPy automatically distributes every array operation across remote GPU clusters.",
                "NumPy converts integers into strings to bypass CPU arithmetic.",
                "Python `for` loops cannot iterate over numbers larger than 64 bits.",
            ],
            "correct_answer": "NumPy executes compiled C/SIMD loops over homogeneous, contiguous typed memory without per-element Python type checking.",
            "explanation": "Vectorized operations avoid Python interpreter loop overhead and pointer chasing.",
            "evaluation_rubric": [
                "1.0: Identifies compiled C loops and homogeneous contiguous memory.",
                "0.0: Selects incorrect hardware/type claims.",
            ],
            "hints": [
                "Think about what Python has to check on every iteration of a dynamic list loop.",
                "NumPy arrays store elements of a single fixed dtype contiguously in memory.",
            ],
        },
    ],
    "supervised_learning_foundations": [
        {
            "prompt": "Why must we evaluate a regression model on a held-out test set (or validation set) rather than judging generalization from training error alone?",
            "question_type": "open_ended",
            "difficulty": "intermediate",
            "target_concept": "supervised_learning_foundations",
            "targeted_gap": "Overfitting and data leakage misconceptions",
            "options": None,
            "correct_answer": "A model can memorize noise in the training set (overfitting), achieving very low training error while performing poorly on unseen data. Evaluating on held-out test data estimates true generalization performance.",
            "explanation": "Train/test splitting separates fitting from evaluation to detect overfitting.",
            "evaluation_rubric": [
                "1.0: Explains overfitting/memorization of training noise and need to measure unseen-data generalization.",
                "0.5: Mentions testing accuracy without connecting to overfitting or generalization.",
            ],
            "hints": [
                "What happens if a high-degree polynomial fits every training point perfectly, including random noise?",
                "What is the real goal of a predictive ML model on new inputs?",
            ],
        },
    ],
    "classification_eval_metrics": [
        {
            "prompt": "When predicting a rare disease affecting 1% of patients, why is Accuracy misleading, and which metrics better capture performance on the positive class?",
            "question_type": "open_ended",
            "difficulty": "intermediate",
            "target_concept": "classification_eval_metrics",
            "targeted_gap": "Class-imbalance trap with accuracy vs precision/recall/F1",
            "options": None,
            "correct_answer": "A trivial model that always predicts negative achieves 99% accuracy while missing 100% of diseased patients. Precision, Recall, F1-score, and PR-AUC better measure positive-class detection and false-alarm trade-offs.",
            "explanation": "Under severe class imbalance, accuracy is dominated by the majority negative class.",
            "evaluation_rubric": [
                "1.0: Explains majority-class bias in accuracy and recommends Precision/Recall/F1 (or PR-AUC).",
                "0.5: Mentions class imbalance or precision/recall without explaining why accuracy fails.",
            ],
            "hints": [
                "What accuracy would a model get if it blindly outputs 'healthy' for every single patient?",
                "Which metrics focus specifically on true positives, false negatives, and false positives?",
            ],
        },
    ],
    "deep_learning_neural_nets": [
        {
            "prompt": "What role do non-linear activation functions (like ReLU or GELU) play in a multi-layer neural network?",
            "question_type": "multiple_choice",
            "difficulty": "intermediate",
            "target_concept": "deep_learning_neural_nets",
            "targeted_gap": "Assuming stacking linear layers increases expressive power",
            "options": [
                "Without non-linear activations, any composition of linear layers collapses into a single linear transformation.",
                "They convert floating-point weights into binary integers to save RAM.",
                "They eliminate the need for backpropagation during training.",
                "They guarantee convex loss surfaces with zero local minima.",
            ],
            "correct_answer": "Without non-linear activations, any composition of linear layers collapses into a single linear transformation.",
            "explanation": "Non-linearities enable multi-layer networks to approximate complex non-linear decision boundaries.",
            "evaluation_rubric": [
                "1.0: Recognizes that linear layers compose into a single linear map without non-linearity.",
                "0.0: Selects incorrect claims about memory, convexity, or backprop.",
            ],
            "hints": [
                "If f(x) = W2(W1 x), can that product be written as a single matrix W_combined x?",
                "How does a network learn curved decision boundaries?",
            ],
        },
    ],
    "transformers_llms": [
        {
            "prompt": "In Scaled Dot-Product Self-Attention, why is the dot product QK^T divided by sqrt(d_k) before applying softmax?",
            "question_type": "open_ended",
            "difficulty": "advanced",
            "target_concept": "transformers_llms",
            "targeted_gap": "Forgetting variance growth and softmax gradient saturation",
            "options": None,
            "correct_answer": "As key dimension d_k grows, the dot products grow large in magnitude (variance scales with d_k), pushing softmax into regions with extremely small gradients. Scaling by 1/sqrt(d_k) keeps variance at 1 and stabilizes gradients.",
            "explanation": "Scaling prevents softmax saturation during backpropagation.",
            "evaluation_rubric": [
                "1.0: Explains dot-product magnitude/variance growth with d_k and resulting softmax saturation/vanishing gradients.",
                "0.5: Mentions numerical stability or softmax without explaining variance or vanishing gradients.",
            ],
            "hints": [
                "If q and k have d_k unit-variance components, what is the variance of their dot product?",
                "What happens to softmax outputs and gradients when input logits are very large?",
            ],
        },
    ],
}


@dataclass
class LLMSettings:
    provider: str = "auto"  # auto | gemini | openai | mock
    model: Optional[str] = None
    fallback_to_mock: bool = True


class OfflineMockLLMClient(BaseLLMClient):
    """Deterministic offline LLM fallback for question generation, evaluation, diagnostics, and hints."""

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> str:
        sys_lower = (system_prompt or "").lower()
        prompt_lower = prompt.lower()

        if "assess the following student recall response" in prompt_lower or "evaluating" in sys_lower:
            return self._evaluate_response(prompt)

        if "provide a single progressive hint" in prompt_lower:
            return self._generate_hint(prompt)

        if "generate" in prompt_lower and "active recall question" in prompt_lower:
            return self._generate_questions(prompt)

        if "diagnostic" in sys_lower:
            return json.dumps({
                "error_type": "INCOMPLETE_UNDERSTANDING",
                "understanding_level": "Partial",
                "severity": "MEDIUM",
                "confidence": 0.78,
                "knowledge_gap": "Needs deeper synthesis of core mechanism.",
            })

        return (
            "Let's work through this step by step. Before I explain further, "
            "try writing out the key rule or invariant in your own words."
        )

    def _detect_concept(self, prompt: str) -> str:
        lower = prompt.lower()
        # Check explicit target concept line first
        match = re.search(r"target concept:\s*([^\n]+)", prompt, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip().lower()
            for key in OFFLINE_QUESTION_BANK:
                if key in candidate or key.replace("_", " ") in candidate:
                    return key

        keyword_map = [
            ("bst_deletion", ["bst deletion", "bst_deletion", "two children", "in-order successor", "successor re-linking"]),
            ("avl_balanced_trees", ["avl", "rotation", "balance factor"]),
            ("binary_search_trees", ["binary search tree", "binary_search_trees", "bst", "in-order traversal"]),
            ("binary_search", ["binary search", "binary_search", "o(log n)", "sorted array"]),
            ("arrays_and_complexity", ["arrays_and_complexity", "big-o", "recursion", "contiguous"]),
            ("transformers_llms", ["transformer", "self-attention", "llm", "scaled dot-product"]),
            ("deep_learning_neural_nets", ["neural network", "deep learning", "backpropagation", "activation"]),
            ("classification_eval_metrics", ["classification", "precision", "recall", "f1", "roc"]),
            ("supervised_learning_foundations", ["regression", "supervised learning", "overfitting", "train/test"]),
            ("data_manipulation_numpy_pandas", ["numpy", "pandas", "vectorization", "dataframe"]),
            ("math_linear_algebra", ["linear algebra", "gradient", "matrix", "vector calculus"]),
            ("python_basics", ["python", "tuple", "dictionary", "list", "set"]),
        ]
        for concept_id, kws in keyword_map:
            if any(kw in lower for kw in kws):
                return concept_id
        return "binary_search_trees"

    def _generate_questions(self, prompt: str) -> str:
        concept = self._detect_concept(prompt)
        pool = list(OFFLINE_QUESTION_BANK.get(concept, OFFLINE_QUESTION_BANK["binary_search_trees"]))

        # Filter out previously seen questions if possible
        seen_section = ""
        if "previously seen questions" in prompt.lower():
            seen_section = prompt.lower().split("previously seen questions", 1)[1]

        fresh = [q for q in pool if q["prompt"].lower()[:40] not in seen_section]
        candidates = fresh if fresh else pool

        count_match = re.search(r"please generate\s+(\d+)\s+active recall", prompt, re.IGNORECASE)
        count = int(count_match.group(1)) if count_match else 1

        # Respect allowed question types if specified
        types_match = re.search(r"allowed question types:\s*([^\n]+)", prompt, re.IGNORECASE)
        if types_match:
            allowed_raw = types_match.group(1).lower()
            filtered = [q for q in candidates if q["question_type"] in allowed_raw]
            if filtered:
                candidates = filtered

        selected = []
        for idx in range(count):
            q = dict(candidates[idx % len(candidates)])
            if idx >= len(candidates):
                q["prompt"] = f"(Follow-up check) {q['prompt']}"
            selected.append(q)
        return json.dumps(selected)

    def _evaluate_response(self, prompt: str) -> str:
        # Extract question JSON and student answer from prompt
        q_match = re.search(r"=== QUESTION DETAILS ===\s*(\{[\s\S]*?\})\s*========================", prompt)
        a_match = re.search(r"=== STUDENT ANSWER ===\s*([\s\S]*?)\s*======================", prompt)

        q_data: Dict[str, Any] = {}
        if q_match:
            try:
                q_data = json.loads(q_match.group(1))
            except json.JSONDecodeError:
                q_data = {}

        student_ans = (a_match.group(1).strip() if a_match else "").strip()
        correct_ans = str(q_data.get("correct_answer", "")).strip()
        q_type = str(q_data.get("question_type", "open_ended")).lower()
        explanation = str(q_data.get("explanation", ""))
        target_concept = str(q_data.get("target_concept", "this concept"))

        if not student_ans:
            return json.dumps({
                "is_correct": False,
                "score": 0.0,
                "feedback": "No answer was submitted. Try writing your best attempt before checking hints.",
                "suggested_review": f"Core principles of {target_concept}",
            })

        # Exact/choice match for MCQ and True/False
        if q_type in ("multiple_choice", "true_false", "fill_in_the_blank"):
            is_exact = student_ans.lower() == correct_ans.lower()
            if is_exact:
                return json.dumps({
                    "is_correct": True,
                    "score": 1.0,
                    "feedback": f"Spot on! {explanation}",
                    "suggested_review": None,
                })
            return json.dumps({
                "is_correct": False,
                "score": 0.15,
                "feedback": f"Not quite. Review the key invariant: {explanation}",
                "suggested_review": target_concept,
            })

        # Token overlap heuristic for open-ended / flashcard answers
        stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "in", "on", "at", "to",
            "of", "for", "and", "or", "with", "that", "this", "it", "by", "as",
            "be", "can", "when", "if", "so", "than", "then", "into", "from",
        }
        ref_tokens = {
            w for w in re.findall(r"[a-z0-9_]+", (correct_ans + " " + explanation).lower())
            if len(w) > 2 and w not in stop_words
        }
        ans_tokens = {
            w for w in re.findall(r"[a-z0-9_]+", student_ans.lower())
            if len(w) > 2 and w not in stop_words
        }

        if not ref_tokens:
            score = 0.7 if len(ans_tokens) >= 4 else 0.3
        else:
            overlap = len(ref_tokens & ans_tokens)
            recall_ratio = overlap / min(len(ref_tokens), 10)
            length_bonus = 0.1 if len(ans_tokens) >= 6 else 0.0
            score = round(min(1.0, max(0.1, recall_ratio * 0.9 + length_bonus)), 2)

        is_correct = score >= 0.7
        if is_correct:
            feedback = f"Strong explanation! You captured the core mechanism. {explanation}"
            suggested_review = None
        elif score >= 0.45:
            feedback = (
                "You're on the right track and covered part of the idea, but a key detail is missing. "
                "Re-check edge cases and how the state/invariant is preserved."
            )
            suggested_review = target_concept
        else:
            feedback = (
                f"Your response misses the core concept for {target_concept}. "
                "Try breaking the problem down step by step or request a hint."
            )
            suggested_review = target_concept

        return json.dumps({
            "is_correct": is_correct,
            "score": score,
            "feedback": feedback,
            "suggested_review": suggested_review,
        })

    def _generate_hint(self, prompt: str) -> str:
        level_match = re.search(r"hint level:\s*(\d+)", prompt, re.IGNORECASE)
        level = int(level_match.group(1)) if level_match else 1
        if level <= 1:
            return "Start by identifying the invariant or rule that must remain true before and after the operation."
        return "Break the problem into cases and trace what happens to each pointer, variable, or gradient step."


class ResilientLLMClient(BaseLLMClient):
    """Wraps a primary live LLM client with automatic fallback to OfflineMockLLMClient."""

    def __init__(self, primary: BaseLLMClient, fallback: Optional[BaseLLMClient] = None):
        self.primary = primary
        self.fallback = fallback or OfflineMockLLMClient()
        self.last_used_provider: str = type(primary).__name__

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        json_mode: bool = False,
    ) -> str:
        try:
            result = self.primary.generate(prompt=prompt, system_prompt=system_prompt, json_mode=json_mode)
            self.last_used_provider = type(self.primary).__name__
            return result
        except Exception:
            self.last_used_provider = "OfflineMockLLMClient (fallback)"
            return self.fallback.generate(prompt=prompt, system_prompt=system_prompt, json_mode=json_mode)


def resolve_llm_client(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    fallback_to_mock: bool = True,
) -> tuple[BaseLLMClient, str]:
    """
    Create the configured LLM client based on settings and available API keys.

    Returns (client, resolved_provider_label).
    """
    chosen = (provider or os.getenv("SAGE_LLM_PROVIDER", "auto")).strip().lower()
    chosen_model = model or os.getenv("SAGE_LLM_MODEL")
    gemini_key = os.getenv("GEMINI_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")

    mock = OfflineMockLLMClient()

    if chosen == "mock":
        return mock, "mock"

    if chosen == "gemini" or (chosen == "auto" and gemini_key):
        if gemini_key:
            live = GeminiLLMClient(api_key=gemini_key, model=chosen_model or "gemini-2.0-flash")
            return (ResilientLLMClient(live, mock) if fallback_to_mock else live), "gemini"
        if fallback_to_mock:
            return mock, "mock"

    if chosen == "openai" or (chosen == "auto" and openai_key):
        if openai_key:
            live = OpenAILLMClient(
                api_key=openai_key,
                model=chosen_model or "gpt-4o-mini",
                base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            )
            return (ResilientLLMClient(live, mock) if fallback_to_mock else live), "openai"
        if fallback_to_mock:
            return mock, "mock"

    return mock, "mock"

