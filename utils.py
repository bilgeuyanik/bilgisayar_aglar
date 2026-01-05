import math
import networkx as nx

class CostCalculator:

  

    def __init__(self, G, w_delay=0.33, w_reliability=0.33, w_resource=0.33):
        self.G = G
        # Ağırlıklar normalize edilir toplamlar 1 olmalı.
        total_w = w_delay + w_reliability + w_resource
        self.w_delay = w_delay / total_w
        self.w_rel = w_reliability / total_w
        self.w_res = w_resource / total_w

    def calculate_path_metrics(self, path, required_bandwidth_mbps=0):
        """
        Bir yolun Gecikme, Guvenilirlik ve Kaynak Maliyetini hesaplar.
        required_bandwidth_mbps: Yolun tasıması gereken minimum bant genişliği (B).
        
        """
        # yol bossa veya gecersizse sonsuz dondur.
        if not path or len(path) < 2:
             return float('inf'), float('inf'), float('inf')

        total_delay = 0
        reliability_cost = 0
        resource_cost = 0

        # Node Maaliyetleri
        # S ve D haric Tutulur.
        # path[0] -> Kaynak, path[-1] -> Hedef
        
        for i, node_id in enumerate(path):
            node_data = self.G.nodes[node_id]

            # Gecikme: Sadece ara node'lar icin
            if i != 0 and i != len(path) - 1:
                total_delay += node_data.get('s_ms', 0)

            # Guvenilirlik: Tum dugumler S ve D dahil
            r_node = node_data.get('r_node', 0.99)
            if r_node > 0:
                reliability_cost += -math.log(r_node)
            else:
                reliability_cost += 100 # Ceza puan eklenir

        # --- 2.Link Maliyetleri ---
        for i in range(len(path) - 1):
            u, v = path[i], path[i+1]

            # Eger haritada boyle bir bag yoksa yol gecersiz sayılır.
            if not self.G.has_edge(u, v):
                return float('inf'), float('inf'), float('inf')

            edge_data = self.G.edges[u, v]
            bw = edge_data.get('capacity_mbps', 100)

            #Talep Edilen Bant Genişliği (B) Kontrolü
            if required_bandwidth_mbps > 0 and required_bandwidth_mbps > bw:
                 return float('inf'), float('inf'), float('inf')

            # Link Gecikmesi 
            total_delay += edge_data.get('delay_ms', 0)

            # Link Guvenilirligi  (Logaritmik toplama donusturulur)
            r_link = edge_data.get('r_link', 0.99)
            if r_link > 0:
                reliability_cost += -math.log(r_link)
            else:
                reliability_cost += 100

            # Kaynak Maliyeti (1 Gbps / Bandwidth) 
            bw = edge_data.get('capacity_mbps', 100)
            if bw > 0:
                resource_cost += (1000.0 / bw)
            else:
                resource_cost += 1000 # Bant genisligi 0 ise buyuk ceza verilir.

        return total_delay, reliability_cost, resource_cost

    def calculate_total_fitness(self, path, required_bandwidth_mbps=0):
        """
        Agirlikli Toplam Yontemi ile tek bir skor uretilir.
        Daha Dusuk puan = Daha iyi yol.
        """
        d, r, res = self.calculate_path_metrics(path, required_bandwidth_mbps)

        # Yol gecersiz ise
        if d == float('inf'):
            return float('inf')

        # Formul: W_delay * Delay + W_rel * Rel_Cost + W_res * Res_Cost 
        total_cost = (self.w_delay * d) + \
                     (self.w_rel * r) + \
                     (self.w_res * res)


        return total_cost
