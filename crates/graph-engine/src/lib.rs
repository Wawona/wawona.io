//! Persistent typed property graph for autonomous website engineering.

use anyhow::{bail, Result};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::{HashMap, HashSet, VecDeque};
use std::fs;
use std::path::Path;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum NodeType {
    Law,
    Goal,
    Task,
    Agent,
    Artifact,
    Candidate,
    Evidence,
    Violation,
    Decision,
    Metric,
    Hypothesis,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum TaskState {
    Pending,
    Ready,
    Running,
    Blocked,
    Evaluating,
    Accepted,
    Rejected,
    Invalidated,
    Failed,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum EdgeType {
    DependsOn,
    Implements,
    Satisfies,
    Violates,
    Produces,
    Evaluates,
    CompetesWith,
    Supersedes,
    Invalidates,
    Blocks,
    Refines,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GraphNode {
    pub id: String,
    pub node_type: NodeType,
    pub description: String,
    pub state: TaskState,
    pub owner: String,
    pub input_hashes: Vec<String>,
    pub output_refs: Vec<String>,
    pub deps: Vec<String>,
    pub criteria: Vec<String>,
    pub evidence: Vec<String>,
    pub retry_count: u32,
    pub resource_budget: String,
    pub failure_reason: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GraphEdge {
    pub from: String,
    pub to: String,
    pub edge_type: EdgeType,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct EngineeringGraph {
    pub version: u32,
    pub nodes: HashMap<String, GraphNode>,
    pub edges: Vec<GraphEdge>,
}

impl EngineeringGraph {
    pub fn new() -> Self {
        Self {
            version: 1,
            nodes: HashMap::new(),
            edges: Vec::new(),
        }
    }

    pub fn upsert_node(&mut self, node: GraphNode) {
        self.nodes.insert(node.id.clone(), node);
    }

    pub fn add_edge(&mut self, from: &str, to: &str, edge_type: EdgeType) {
        self.edges.push(GraphEdge {
            from: from.into(),
            to: to.into(),
            edge_type,
        });
    }

    pub fn save(&self, path: &Path) -> Result<()> {
        if let Some(p) = path.parent() {
            fs::create_dir_all(p)?;
        }
        let tmp = path.with_extension("json.tmp");
        fs::write(&tmp, serde_json::to_string_pretty(self)?)?;
        fs::rename(&tmp, path)?;
        Ok(())
    }

    pub fn load(path: &Path) -> Result<Self> {
        let raw = fs::read_to_string(path)?;
        Ok(serde_json::from_str(&raw)?)
    }

    /// Detect cycles among DEPENDS_ON edges in the executable DAG.
    pub fn detect_dependency_cycles(&self) -> Vec<Vec<String>> {
        let mut adj: HashMap<&str, Vec<&str>> = HashMap::new();
        for e in &self.edges {
            if e.edge_type == EdgeType::DependsOn {
                adj.entry(e.from.as_str()).or_default().push(e.to.as_str());
            }
        }
        let mut cycles = Vec::new();
        let mut visiting = HashSet::new();
        let mut visited = HashSet::new();
        let mut stack = Vec::new();

        fn dfs(
            n: &str,
            adj: &HashMap<&str, Vec<&str>>,
            visiting: &mut HashSet<String>,
            visited: &mut HashSet<String>,
            stack: &mut Vec<String>,
            cycles: &mut Vec<Vec<String>>,
        ) {
            if visited.contains(n) {
                return;
            }
            if visiting.contains(n) {
                if let Some(i) = stack.iter().position(|s| s == n) {
                    let mut c = stack[i..].to_vec();
                    c.push(n.to_string());
                    cycles.push(c);
                }
                return;
            }
            visiting.insert(n.to_string());
            stack.push(n.to_string());
            if let Some(ns) = adj.get(n) {
                for m in ns {
                    dfs(m, adj, visiting, visited, stack, cycles);
                }
            }
            stack.pop();
            visiting.remove(n);
            visited.insert(n.to_string());
        }

        for id in self.nodes.keys() {
            dfs(
                id,
                &adj,
                &mut visiting,
                &mut visited,
                &mut stack,
                &mut cycles,
            );
        }
        cycles
    }

    pub fn ready_tasks(&self) -> Vec<String> {
        let mut ready = Vec::new();
        for (id, node) in &self.nodes {
            if node.node_type != NodeType::Task {
                continue;
            }
            if node.state != TaskState::Pending && node.state != TaskState::Ready {
                continue;
            }
            let deps_ok = node.deps.iter().all(|d| {
                self.nodes
                    .get(d)
                    .map(|n| {
                        matches!(
                            n.state,
                            TaskState::Accepted | TaskState::Evaluating
                        ) || n.node_type != NodeType::Task
                    })
                    .unwrap_or(false)
                    || self
                        .nodes
                        .get(d)
                        .map(|n| n.node_type != NodeType::Task)
                        .unwrap_or(false)
            });
            // Also: DEPENDS_ON edges
            let edge_deps_ok = self
                .edges
                .iter()
                .filter(|e| e.from == *id && e.edge_type == EdgeType::DependsOn)
                .all(|e| {
                    self.nodes
                        .get(&e.to)
                        .map(|n| {
                            n.node_type != NodeType::Task
                                || matches!(n.state, TaskState::Accepted)
                        })
                        .unwrap_or(false)
                });
            if deps_ok && edge_deps_ok {
                ready.push(id.clone());
            }
        }
        ready.sort();
        ready
    }

    pub fn mark(&mut self, id: &str, state: TaskState, failure: Option<String>) -> Result<()> {
        let n = self
            .nodes
            .get_mut(id)
            .ok_or_else(|| anyhow::anyhow!("missing node {id}"))?;
        n.state = state;
        n.failure_reason = failure;
        Ok(())
    }
}

pub fn content_hash(bytes: &[u8]) -> String {
    let mut h = Sha256::new();
    h.update(bytes);
    hex::encode(h.finalize())
}

pub fn seed_mission_graph() -> EngineeringGraph {
    let mut g = EngineeringGraph::new();
    let laws = [
        ("law-L01", "Canonical brand assets"),
        ("law-L06", "WCAG AA hard gate"),
        ("law-L11", "Content preservation"),
        ("law-L14", "Static without WASM"),
        ("law-L19", "No unauthorized deploy"),
    ];
    for (id, desc) in laws {
        g.upsert_node(GraphNode {
            id: id.into(),
            node_type: NodeType::Law,
            description: desc.into(),
            state: TaskState::Accepted,
            owner: "A00".into(),
            input_hashes: vec![],
            output_refs: vec!["engineering/laws/laws.json".into()],
            deps: vec![],
            criteria: vec![],
            evidence: vec![],
            retry_count: 0,
            resource_budget: "n/a".into(),
            failure_reason: None,
        });
    }

    let tasks = [
        ("task-baseline", "Repo discovery + baseline", "A00", TaskState::Running),
        ("task-base32", "Implement Base32 compiler", "A01", TaskState::Ready),
        ("task-arch", "WASM/SSG architecture ADR", "A07", TaskState::Accepted),
        ("task-migrate-scan", "Content graph scan", "A08", TaskState::Ready),
        ("task-design-alpha", "Design candidate Alpha", "A04", TaskState::Pending),
        ("task-design-beta", "Design candidate Beta", "A05", TaskState::Pending),
        ("task-design-gamma", "Design candidate Gamma", "A06", TaskState::Pending),
        ("task-site-stub", "Static site stub renderer", "A10", TaskState::Pending),
        ("task-accept", "Independent acceptance", "A18", TaskState::Pending),
    ];
    for (id, desc, owner, state) in tasks {
        g.upsert_node(GraphNode {
            id: id.into(),
            node_type: NodeType::Task,
            description: desc.into(),
            state,
            owner: owner.into(),
            input_hashes: vec![],
            output_refs: vec![],
            deps: vec![],
            criteria: vec!["laws.json".into()],
            evidence: vec![],
            retry_count: 0,
            resource_budget: "default".into(),
            failure_reason: None,
        });
    }

    g.add_edge("task-base32", "law-L01", EdgeType::Satisfies);
    g.add_edge("task-design-alpha", "task-base32", EdgeType::DependsOn);
    g.add_edge("task-design-beta", "task-base32", EdgeType::DependsOn);
    g.add_edge("task-design-gamma", "task-base32", EdgeType::DependsOn);
    g.add_edge("task-design-alpha", "task-design-beta", EdgeType::CompetesWith);
    g.add_edge("task-design-beta", "task-design-gamma", EdgeType::CompetesWith);
    g.add_edge("task-site-stub", "task-arch", EdgeType::DependsOn);
    g.add_edge("task-site-stub", "task-migrate-scan", EdgeType::DependsOn);
    g.add_edge("task-accept", "task-site-stub", EdgeType::DependsOn);
    g.add_edge("task-accept", "law-L19", EdgeType::Satisfies);

    g.upsert_node(GraphNode {
        id: "decision-adr-007".into(),
        node_type: NodeType::Decision,
        description: "Custom Rust SSG + optional WASM".into(),
        state: TaskState::Accepted,
        owner: "A07".into(),
        input_hashes: vec![],
        output_refs: vec!["engineering/decisions/ADR-007-static-rust-ssg.md".into()],
        deps: vec![],
        criteria: vec![],
        evidence: vec![],
        retry_count: 0,
        resource_budget: "n/a".into(),
        failure_reason: None,
    });
    g.add_edge("task-arch", "decision-adr-007", EdgeType::Produces);
    g
}

pub fn assert_no_cycles(g: &EngineeringGraph) -> Result<()> {
    let cycles = g.detect_dependency_cycles();
    if !cycles.is_empty() {
        bail!("dependency cycles: {cycles:?}");
    }
    Ok(())
}

/// Topological schedule hint (Kahn) over DEPENDS_ON.
pub fn schedule_order(g: &EngineeringGraph) -> Result<Vec<String>> {
    assert_no_cycles(g)?;
    let mut indeg: HashMap<String, usize> = HashMap::new();
    let mut adj: HashMap<String, Vec<String>> = HashMap::new();
    for id in g.nodes.keys() {
        indeg.entry(id.clone()).or_insert(0);
    }
    for e in &g.edges {
        if e.edge_type == EdgeType::DependsOn {
            // from depends on to → edge from→to means to must complete first
            adj.entry(e.to.clone()).or_default().push(e.from.clone());
            *indeg.entry(e.from.clone()).or_insert(0) += 1;
            indeg.entry(e.to.clone()).or_insert(0);
        }
    }
    let mut q: VecDeque<String> = indeg
        .iter()
        .filter(|(_, d)| **d == 0)
        .map(|(k, _)| k.clone())
        .collect();
    let mut order = Vec::new();
    while let Some(n) = q.pop_front() {
        order.push(n.clone());
        if let Some(ns) = adj.get(&n) {
            for m in ns {
                if let Some(d) = indeg.get_mut(m) {
                    *d -= 1;
                    if *d == 0 {
                        q.push_back(m.clone());
                    }
                }
            }
        }
    }
    Ok(order)
}
