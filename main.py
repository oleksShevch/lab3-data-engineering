import tkinter as tk
from tkinter import ttk, messagebox
import rdflib
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from models import Actor, SystemComponent, SensorMetric, DataFile

DB_FILE = 'sqlite:///smart_energy.db'
ONTOLOGY_FILE = 'ontology.rdf'
ONTOLOGY_FORMAT = 'xml'


class SmartSearchEngine:
    def __init__(self):
        self.graph = rdflib.Graph()
        try:
            self.graph.parse(ONTOLOGY_FILE, format=ONTOLOGY_FORMAT)
            print("Базу Знань (Онтологію) завантажено успішно.")
        except Exception as e:
            print(f"Помилка завантаження онтології: {e}")
            self.graph = None

        self.engine = create_engine(DB_FILE)
        self.Session = sessionmaker(bind=self.engine)

    def search(self, keyword):
        if not self.graph:
            return "Онтологія не підключена"

        results = []
        session = self.Session()

        query = f"""
        SELECT ?subject ?type
        WHERE {{
            ?subject a ?type .
            FILTER regex(str(?subject), "{keyword}", "i")
        }}
        """

        try:
            qres = self.graph.query(query)
        except Exception as e:
            return f"SPARQL Error: {e}"

        for row in qres:
            entity_name = str(row.subject).split('#')[-1]
            entity_type = str(row.type).split('#')[-1]

            if entity_type == "NamedIndividual":
                continue

            db_info = "Деталі в БД не знайдено"


            if entity_type in ["Developer", "HumanUser", "SmartEnergySubsystem", "AutomatedSystem", "Actor"]:
                stmt = select(Actor).where(
                    (Actor.username.like(f"%{entity_name}%")) |
                    (Actor.name.like(f"%{entity_name}%"))
                )
                record = session.execute(stmt).scalars().first()

                if record:
                    db_info = f"Role: {record.role}, Token: {record.token[:10]}..." if record.token else f"Role: {record.role}"

            elif entity_type in ["SensorMetrics", "TimeSeries", "StructuredData"]:
                stmt = select(SensorMetric).where(
                    SensorMetric.metric_name.like(f"%{entity_name}%")
                )
                record = session.execute(stmt).scalars().first()

                if record:
                    db_info = f"Value: {record.value} {record.unit}, Date: {record.timestamp}"

            elif entity_type in ["ConfigurationFile", "ModelFile", "Documentation", "SemiStructuredData",
                                 "UnstructuredData"]:
                stmt = select(DataFile).where(
                    DataFile.file_name.like(f"%{entity_name}%")
                )
                record = session.execute(stmt).scalars().first()

                if record:
                    db_info = f"Format: {record.format}, Type: {record.file_type}"

            elif entity_type in ["StorageSystem", "CacheStorage", "DocumentOrientedStorage",
                                 "APIService", "Controller", "SecurityModule", "SoftwareModule"]:
                stmt = select(SystemComponent).where(
                    SystemComponent.name.like(f"%{entity_name}%")
                )
                record = session.execute(stmt).scalars().first()

                if record:
                    host_info = f"{record.host}:{record.port}" if record.port else "N/A"
                    db_info = f"Host: {host_info}, Type: {record.component_type}"

            results.append({
                "Entity": entity_name,
                "Type": entity_type,
                "DB Info": db_info
            })

        session.close()
        return results


class SearchApp:
    def __init__(self, root):
        self.engine = SmartSearchEngine()
        root.title("SmartEnergy Knowledge Base")
        root.geometry("900x450")

        style = ttk.Style()
        style.configure("Treeview.Heading", font=('Arial', 10, 'bold'))
        style.configure("Treeview", rowheight=25)

        frame_top = tk.Frame(root, pady=15, bg="#f0f0f0")
        frame_top.pack(fill=tk.X)

        tk.Label(frame_top, text="Введіть термін:", bg="#f0f0f0").pack(side=tk.LEFT, padx=15)

        self.entry = tk.Entry(frame_top, width=30, font=('Arial', 11))
        self.entry.pack(side=tk.LEFT, padx=5)

        self.entry.bind('<Return>', lambda event: self.run_search())

        btn = tk.Button(frame_top, text="ПОШУК", command=self.run_search, bg="#4CAF50", fg="white",
                        font=('Arial', 10, 'bold'))
        btn.pack(side=tk.LEFT, padx=15)

        columns = ("Entity", "Type", "DB Info")
        self.tree = ttk.Treeview(root, columns=columns, show="headings")

        self.tree.heading("Entity", text="Сутність (з Онтології)")
        self.tree.heading("Type", text="Клас (Тип)")
        self.tree.heading("DB Info", text="Деталі (з SQL БД)")

        self.tree.column("Entity", width=250)
        self.tree.column("Type", width=200)
        self.tree.column("DB Info", width=400)

        scrollbar = ttk.Scrollbar(root, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def run_search(self):
        query = self.entry.get()
        if not query:
            return

        for i in self.tree.get_children():
            self.tree.delete(i)

        results = self.engine.search(query)

        if isinstance(results, list):
            if not results:
                messagebox.showinfo("Інфо", "Нічого не знайдено.")
            for res in results:
                self.tree.insert("", tk.END, values=(res["Entity"], res["Type"], res["DB Info"]))
        else:
            messagebox.showerror("Помилка", results)


if __name__ == "__main__":
    root = tk.Tk()
    app = SearchApp(root)
    root.mainloop()