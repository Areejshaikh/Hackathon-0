#!/usr/bin/env python3
"""
Bronze Tier AI Employee - Task Planner

This script analyzes all tasks in the Needs_Action folder and creates a planning document.
It does NOT complete tasks - only creates a strategic plan.

Usage:
    python Core/task_planner.py
"""

import os
from datetime import datetime
from pathlib import Path
import re


# Configuration
BASE_DIR = Path(__file__).parent.parent
NEEDS_ACTION_DIR = BASE_DIR / "Needs_Action"
PLANS_DIR = BASE_DIR / "Plans"


def ensure_directories_exist():
    """Make sure required directories exist."""
    PLANS_DIR.mkdir(parents=True, exist_ok=True)


def read_task_file(filepath):
    """
    Read a task file and return its content.
    """
    with open(filepath, 'r') as f:
        return f.read()


def parse_task_metadata(content):
    """
    Extract metadata from task file frontmatter.
    Returns a dictionary with type, status, priority, source, filename, created_at.
    """
    metadata = {}

    # Find frontmatter between --- markers
    frontmatter_match = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if frontmatter_match:
        frontmatter = frontmatter_match.group(1)
        for line in frontmatter.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                metadata[key.strip()] = value.strip()

    return metadata


def extract_task_description(content):
    """
    Extract the main task description from content (after frontmatter).
    """
    # Remove frontmatter
    content_no_frontmatter = re.sub(r'^---\n.*?\n---\n', '', content, flags=re.DOTALL)
    
    # Get first few lines as description (up to first ## or first 200 chars)
    lines = content_no_frontmatter.strip().split('\n')
    description_lines = []
    
    for line in lines:
        line = line.strip()
        if line.startswith('#'):
            continue  # Skip headers
        if line.startswith('- ['):
            break  # Stop at checklist
        if line:
            description_lines.append(line)
        if len(' '.join(description_lines)) > 200:
            break
    
    return ' '.join(description_lines)[:300]


def analyze_task_complexity(content, metadata):
    """
    Analyze task complexity based on content and metadata.
    Returns: 'simple', 'medium', or 'complex'
    """
    complexity_score = 0
    
    # Check priority
    priority = metadata.get('priority', 'medium').lower()
    if priority == 'high':
        complexity_score += 2
    elif priority == 'medium':
        complexity_score += 1
    
    # Count checklist items
    checklist_count = len(re.findall(r'- \[', content))
    if checklist_count > 5:
        complexity_score += 2
    elif checklist_count > 2:
        complexity_score += 1
    
    # Check for related files
    related_files = metadata.get('related_files', '[]')
    if related_files != '[]' and related_files != '':
        complexity_score += 1
    
    # Determine complexity level
    if complexity_score >= 4:
        return 'complex'
    elif complexity_score >= 2:
        return 'medium'
    else:
        return 'simple'


def identify_risks_and_unclear_items(tasks):
    """
    Analyze tasks for potential risks or unclear items.
    """
    risks = []
    
    for task in tasks:
        filename = task['filename']
        content = task['content']
        metadata = task['metadata']
        
        # Check for missing priority
        if not metadata.get('priority'):
            risks.append(f"- **{filename}**: Missing priority level")
        
        # Check for missing type
        if not metadata.get('type'):
            risks.append(f"- **{filename}**: Missing task type classification")
        
        # Check for empty or minimal description
        description = extract_task_description(content)
        if len(description) < 20:
            risks.append(f"- **{filename}**: Description may be too vague")
        
        # Check for high priority with many checklist items
        if metadata.get('priority', '').lower() == 'high':
            checklist_count = len(re.findall(r'- \[', content))
            if checklist_count > 5:
                risks.append(f"- **{filename}**: High priority task with {checklist_count} steps - may need breakdown")
        
        # Check for related files that might not exist
        related = metadata.get('related_files', '[]')
        if related != '[]' and related != '':
            # Just note that dependencies exist
            risks.append(f"- **{filename}**: Has file dependencies - verify accessibility")
    
    return risks


def suggest_execution_order(tasks):
    """
    Suggest an order of execution based on priority, complexity, and dependencies.
    """
    # Sort by priority first, then by complexity (simpler first within same priority)
    priority_order = {'high': 0, 'medium': 1, 'low': 2}
    complexity_order = {'simple': 0, 'medium': 1, 'complex': 2}
    
    sorted_tasks = sorted(
        tasks,
        key=lambda t: (
            priority_order.get(t['metadata'].get('priority', 'medium').lower(), 1),
            complexity_order.get(t['complexity'], 1)
        )
    )
    
    return sorted_tasks


def generate_strategy_paragraph(tasks, task_types, risks):
    """
    Generate a short strategy paragraph for task execution.
    """
    if not tasks:
        return "No tasks currently pending. Monitor the Inbox folder for new items."
    
    strategy_parts = []
    
    # Count by priority
    high_priority = sum(1 for t in tasks if t['metadata'].get('priority', '').lower() == 'high')
    medium_priority = sum(1 for t in tasks if t['metadata'].get('priority', '').lower() == 'medium')
    low_priority = sum(1 for t in tasks if t['metadata'].get('priority', '').lower() == 'low')
    
    strategy_parts.append(f"Begin with the {high_priority} high-priority task(s) to address urgent needs.")
    
    if high_priority > 0:
        strategy_parts.append("Tackle simpler high-priority items first to build momentum and clear blockers.")
    
    if len(task_types) > 1:
        strategy_parts.append(f"Consider batching similar task types ({', '.join(task_types)}) for efficiency.")
    
    if risks:
        strategy_parts.append("Review identified risks before starting each task and clarify ambiguities early.")
    
    strategy_parts.append("Process tasks sequentially to maintain focus, updating the Dashboard after each completion.")
    
    return ' '.join(strategy_parts)


def create_plan_file(tasks, task_types, risks, ordered_tasks):
    """
    Create the plan markdown file in the Plans folder.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    plan_filename = f"Plan_{timestamp}.md"
    plan_path = PLANS_DIR / plan_filename
    
    # Generate strategy
    strategy = generate_strategy_paragraph(tasks, task_types, risks)
    
    # Build the plan content
    plan_content = f"""---
type: plan
status: pending
created_at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
total_tasks: {len(tasks)}
---

# Task Execution Plan

**Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}  
**Total Pending Tasks:** {len(tasks)}

---

## Summary of Pending Tasks

| # | Filename | Type | Priority | Complexity |
|---|----------|------|----------|------------|
"""
    
    for i, task in enumerate(ordered_tasks, 1):
        filename = task['filename']
        task_type = task['metadata'].get('type', 'unknown')
        priority = task['metadata'].get('priority', 'not set')
        complexity = task['complexity']
        plan_content += f"| {i} | {filename} | {task_type} | {priority} | {complexity} |\n"
    
    plan_content += f"""
### Task Type Breakdown
"""
    
    for task_type, count in task_types.items():
        plan_content += f"- **{task_type}**: {count} task(s)\n"
    
    plan_content += f"""
---

## Suggested Order of Execution

1. **Phase 1 - High Priority (Immediate)**
"""
    
    high_priority_tasks = [t for t in ordered_tasks if t['metadata'].get('priority', '').lower() == 'high']
    for task in high_priority_tasks:
        desc = extract_task_description(task['content'])[:100]
        plan_content += f"   - {task['filename']}: {desc}...\n"
    
    if not high_priority_tasks:
        plan_content += "   - No high priority tasks\n"
    
    plan_content += f"""
2. **Phase 2 - Medium Priority (Next)**
"""
    
    medium_priority_tasks = [t for t in ordered_tasks if t['metadata'].get('priority', '').lower() == 'medium']
    for task in medium_priority_tasks:
        desc = extract_task_description(task['content'])[:100]
        plan_content += f"   - {task['filename']}: {desc}...\n"
    
    if not medium_priority_tasks:
        plan_content += "   - No medium priority tasks\n"
    
    plan_content += f"""
3. **Phase 3 - Low Priority (When Available)**
"""
    
    low_priority_tasks = [t for t in ordered_tasks if t['metadata'].get('priority', '').lower() == 'low']
    for task in low_priority_tasks:
        desc = extract_task_description(task['content'])[:100]
        plan_content += f"   - {task['filename']}: {desc}...\n"
    
    if not low_priority_tasks:
        plan_content += "   - No low priority tasks\n"
    
    plan_content += f"""
---

## Risks and Unclear Items

"""
    
    if risks:
        for risk in risks:
            plan_content += f"{risk}\n"
    else:
        plan_content += "No significant risks identified. All tasks appear well-defined.\n"
    
    plan_content += f"""
---

## Strategy

{strategy}

---

*This is a planning document only. Tasks remain in Needs_Action folder until processed by task_processor.py*
"""
    
    # Write the plan file
    with open(plan_path, 'w') as f:
        f.write(plan_content)
    
    return plan_path


def create_all_tasks_plan():
    """
    Main function to analyze tasks and create a plan.
    """
    print("=" * 50)
    print("Bronze Tier AI Employee - Task Planner")
    print("=" * 50)
    print(f"Analyzing tasks from: {NEEDS_ACTION_DIR}")
    print()
    
    ensure_directories_exist()
    
    # Get all .md files in Needs_Action
    task_files = list(NEEDS_ACTION_DIR.glob("*.md"))
    
    if not task_files:
        print("[INFO] No tasks found in Needs_Action folder.")
        print("[INFO] Creating empty plan note.")
        
        # Create a note indicating no tasks
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        plan_filename = f"Plan_{timestamp}.md"
        plan_path = PLANS_DIR / plan_filename
        
        plan_content = f"""---
type: plan
status: pending
created_at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
total_tasks: 0
---

# Task Execution Plan

**Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}  
**Total Pending Tasks:** 0

---

## Summary

No tasks currently pending in the Needs_Action folder.

---

## Strategy

No tasks currently pending. Monitor the Inbox folder for new items to process.

---

*This is a planning document only.*
"""
        with open(plan_path, 'w') as f:
            f.write(plan_content)
        
        print(f"[PLAN CREATED] {plan_path}")
        return
    
    print(f"[INFO] Found {len(task_files)} task(s) to analyze\n")
    
    # Analyze each task
    tasks = []
    task_types = {}
    
    for task_file in task_files:
        print(f"[ANALYZING] {task_file.name}")
        
        try:
            content = read_task_file(task_file)
            metadata = parse_task_metadata(content)
            complexity = analyze_task_complexity(content, metadata)
            
            task_info = {
                'filename': task_file.name,
                'content': content,
                'metadata': metadata,
                'complexity': complexity
            }
            tasks.append(task_info)
            
            # Track task types
            task_type = metadata.get('type', 'unknown')
            task_types[task_type] = task_types.get(task_type, 0) + 1
            
            print(f"  → Type: {task_type}, Priority: {metadata.get('priority', 'not set')}, Complexity: {complexity}")
            
        except Exception as e:
            print(f"  ✗ Error analyzing: {e}")
    
    print()
    
    # Identify risks
    risks = identify_risks_and_unclear_items(tasks)
    
    # Suggest execution order
    ordered_tasks = suggest_execution_order(tasks)
    
    # Create plan file
    plan_path = create_plan_file(tasks, task_types, risks, ordered_tasks)
    
    print("=" * 50)
    print(f"[PLAN CREATED] {plan_path}")
    print(f"[SUMMARY] {len(tasks)} tasks analyzed, {len(risks)} potential risks identified")
    print("=" * 50)


if __name__ == "__main__":
    create_all_tasks_plan()
