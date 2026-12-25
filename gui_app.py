import os
import time
import random
import threading
import queue
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class ChronoFlowEngine:
    def __init__(self):
        self.graph = nx.DiGraph()
        self.node_states = {}
        self.multiverse_branch = "main"
        self.build_default_graph()

    def build_default_graph(self):
        self.graph.clear()
        stages = [
            ("Checkout", "Idle", "Git clone & submodule sync"),
            ("Lint", "Idle", "ESLint & Black formatting check"),
            ("Unit Test", "Idle", "PyTest & Jest parallel execution"),
            ("Security Scan", "Idle", "Snyk vulnerability & SBOM gen"),
            ("Build Docker", "Idle", "Multi-arch container image build"),
            ("Integration", "Idle", "End-to-end API test suite"),
            ("Deploy Staging", "Idle", "Kubernetes rollout to staging"),
            ("Deploy Prod", "Idle", "Zero-downtime production release")
        ]
        for node, state, desc in stages:
            self.graph.add_node(node, state=state, description=desc)
            self.node_states[node] = state

        edges = [
            ("Checkout", "Lint"),
            ("Checkout", "Unit Test"),
            ("Lint", "Security Scan"),
            ("Unit Test", "Security Scan"),
            ("Security Scan", "Build Docker"),
            ("Build Docker", "Integration"),
            ("Integration", "Deploy Staging"),
            ("Deploy Staging", "Deploy Prod")
        ]
        self.graph.add_edges_from(edges)

    def reset_all(self):
        for node in self.graph.nodes():
            self.graph.nodes[node]["state"] = "Idle"
            self.node_states[node] = "Idle"

class ChronoFlowApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("ChronoFlow: Multiverse CI Pipeline & Artifact Dependency Studio")
        self.geometry("1400x850")
        
        self.engine = ChronoFlowEngine()
        self.sim_queue = queue.Queue()
        self.is_simulating = False
        
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        self.setup_sidebar()
        self.setup_main_canvas()
        self.setup_inspector_panel()
        
        self.update_graph_visualization()
        self.after(100, self.process_simulation_queue)

    def setup_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=260, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="CHRONOFLOW", font=ctk.CTkFont(size=22, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        self.sub_label = ctk.CTkLabel(self.sidebar_frame, text="Pipeline Studio v2.4", font=ctk.CTkFont(size=11), text_color="gray"
        )
        self.sub_label.grid(row=1, column=0, padx=20, pady=(0, 20))

        self.btn_run = ctk.CTkButton(self.sidebar_frame, text="▶ Run Simulation", fg_color="#28a745", hover_color="#218838", command=self.start_simulation)
        self.btn_run.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        self.btn_pause = ctk.CTkButton(self.sidebar_frame, text="⏸ Pause / Halt", fg_color="#ffc107", text_color="black", hover_color="#e0a800", command=self.pause_simulation)
        self.btn_pause.grid(row=3, column=0, padx=20, pady=10, sticky="ew")

        self.btn_rollback = ctk.CTkButton(self.sidebar_frame, text="↺ Rollback State", fg_color="#dc3545", hover_color="#c82333", command=self.rollback_pipeline)
        self.btn_rollback.grid(row=4, column=0, padx=20, pady=10, sticky="ew")

        self.sep = ctk.CTkFrame(self.sidebar_frame, height=2, fg_color="gray30")
        self.sep.grid(row=5, column=0, padx=20, pady=15, sticky="ew")

        self.branch_label = ctk.CTkLabel(self.sidebar_frame, text="Multiverse Branch:", font=ctk.CTkFont(size=12, weight="bold"))
        self.branch_label.grid(row=6, column=0, padx=20, pady=(5, 0), sticky="w")

        self.branch_menu = ctk.CTkOptionMenu(self.sidebar_frame, values=["main", "feature/auth-v2", "hotfix/sec-911", "experimental/ai-test"], command=self.change_branch)
        self.branch_menu.grid(row=7, column=0, padx=20, pady=10, sticky="ew")

        self.status_box = ctk.CTkTextbox(self.sidebar_frame, height=120, font=ctk.CTkFont(size=11))
        self.status_box.grid(row=8, column=0, padx=20, pady=(10, 20), sticky="nsew")
        self.log_message("System initialized. Ready for simulation.")

    def setup_main_canvas(self):
        self.canvas_frame = ctk.CTkFrame(self, fg_color="#1a1a1a")
        self.canvas_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.canvas_frame.grid_rowconfigure(0, weight=1)
        self.canvas_frame.grid_columnconfigure(0, weight=1)

        self.fig, self.ax = plt.subplots(figsize=(8, 6))
        self.fig.patch.set_facecolor('#1a1a1a')
        self.ax.set_facecolor('#1a1a1a')

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.canvas_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")

    def setup_inspector_panel(self):
        self.inspector_frame = ctk.CTkFrame(self, width=320, corner_radius=0)
        self.inspector_frame.grid(row=0, column=2, sticky="nsew")
        self.inspector_frame.grid_rowconfigure(5, weight=1)

        self.insp_title = ctk.CTkLabel(self.inspector_frame, text="Node & Artifact Inspector", font=ctk.CTkFont(size=16, weight="bold"))
        self.insp_title.grid(row=0, column=0, padx=20, pady=20, sticky="w")

        self.lbl_selected_node = ctk.CTkLabel(self.inspector_frame, text="Selected Node: None", font=ctk.CTkFont(size=13, weight="bold"), text_color="#00adb5")
        self.lbl_selected_node.grid(row=1, column=0, padx=20, pady=5, sticky="w")

        self.lbl_node_state = ctk.CTkLabel(self.inspector_frame, text="Status: ---", font=ctk.CTkFont(size=12))
        self.lbl_node_state.grid(row=2, column=0, padx=20, pady=5, sticky="w")

        self.lbl_desc_title = ctk.CTkLabel(self.inspector_frame, text="Pipeline Description:", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_desc_title.grid(row=3, column=0, padx=20, pady=(15, 2), sticky="w")

        self.txt_desc = ctk.CTkTextbox(self.inspector_frame, height=80, font=ctk.CTkFont(size=11))
        self.txt_desc.grid(row=4, column=0, padx=20, pady=5, sticky="ew")
        self.txt_desc.configure(state="disabled")

        self.logs_label = ctk.CTkLabel(self.inspector_frame, text="Artifact & Execution Stream:", font=ctk.CTkFont(size=12, weight="bold"))
        self.logs_label.grid(row=5, column=0, padx=20, pady=(15, 2), sticky="w")

        self.txt_logs = ctk.CTkTextbox(self.inspector_frame, height=250, font=ctk.CTkFont(family="Courier", size=10))
        self.txt_logs.grid(row=6, column=0, padx=20, pady=(5, 20), sticky="nsew")

    def log_message(self, msg):
        timestamp = time.strftime("[%H:%M:%S] ")
        self.status_box.insert("end", timestamp + msg + "\n")
        self.status_box.see("end")

    def update_graph_visualization(self, highlighted_node=None):
        self.ax.clear()
        self.ax.set_facecolor('#1a1a1a')
        
        pos = {
            "Checkout": (0, 2),
            "Lint": (1, 3),
            "Unit Test": (1, 1),
            "Security Scan": (2, 2),
            "Build Docker": (3, 2),
            "Integration": (4, 2),
            "Deploy Staging": (5, 2),
            "Deploy Prod": (6, 2)
        }

        node_colors = []
        for node in self.engine.graph.nodes():
            state = self.engine.graph.nodes[node].get("state", "Idle")
            if node == highlighted_node:
                node_colors.append("#ffaa00")
            elif state == "Success":
                node_colors.append("#28a745")
            elif state == "Running":
                node_colors.append("#17a2b8")
            elif state == "Failed":
                node_colors.append("#dc3545")
            else:
                node_colors.append("#4a4a4a")

        nx.draw_networkx_nodes(self.engine.graph, pos, ax=self.ax, node_color=node_colors, node_size=1800, edgecolors="white", linewidths=1.5)
        nx.draw_networkx_edges(self.engine.graph, pos, ax=self.ax, edge_color="gray", width=2, arrowsize=20, connectionstyle="arc3,rad=0.0")
        nx.draw_networkx_labels(self.engine.graph, pos, ax=self.ax, font_size=9, font_color="white", font_weight="bold")

        self.ax.axis('off')
        self.fig.tight_layout()
        self.canvas.draw()

    def start_simulation(self):
        if self.is_simulating:
            return
        self.is_simulating = True
        self.log_message(f"Starting pipeline simulation on branch '{self.engine.multiverse_branch}'...")
        threading.Thread(target=self._run_simulation_task, daemon=True).start()

    def _run_simulation_task(self):
        try:
            for node in nx.topological_sort(self.engine.graph):
                if not self.is_simulating:
                    break
                self.sim_queue.put(("state", node, "Running"))
                time.sleep(random.uniform(0.6, 1.2))
                
                # Simulate random minor failure in test branches for realism
                if node == "Integration" and self.engine.multiverse_branch == "experimental/ai-test" and random.random() < 0.5:
                    self.sim_queue.put(("state", node, "Failed"))
                    self.sim_queue.put(("log", f"ERROR: Integration test suite failed for AI model packaging."))
                    self.is_simulating = False
                    break
                else:
                    self.sim_queue.put(("state", node, "Success"))
                    self.sim_queue.put(("log", f"SUCCESS: Artifact compiled and verified for [{node}]."))
                    
            if self.is_simulating:
                self.sim_queue.put(("log", "All pipeline stages completed successfully!"))
                self.is_simulating = False
        except Exception as e:
            self.sim_queue.put(("log", f"Simulation exception: {str(e)}"))
            self.is_simulating = False

    def process_simulation_queue(self):
        try:
            while True:
                item = self.sim_queue.get_nowait()
                if item[0] == "state":
                    node, state = item[1], item[2]
                    self.engine.graph.nodes[node]["state"] = state
                    self.engine.node_states[node] = state
                    self.update_graph_visualization(highlighted_node=node)
                    
                    # Update inspector if currently selected
                    self.lbl_node_state.configure(text=f"Status: {state}")
                elif item[0] == "log":
                    self.txt_logs.insert("end", item[1] + "\n")
                    self.txt_logs.see("end")
        except queue.Empty:
            pass
        self.after(100, self.process_simulation_queue)

    def pause_simulation(self):
        self.is_simulating = False
        self.log_message("Simulation paused by operator.")

    def rollback_pipeline(self):
        self.is_simulating = False
        self.engine.reset_all()
        self.update_graph_visualization()
        self.log_message("Pipeline state rolled back to pristine initial condition.")
        self.txt_logs.delete("1.0", "end")

    def change_branch(self, choice):
        self.engine.multiverse_branch = choice
        self.rollback_pipeline()
        self.log_message(f"Switched multiverse context to branch: {choice}")

if __name__ == "__main__":
    app = ChronoFlowApp()
    app.mainloop()
