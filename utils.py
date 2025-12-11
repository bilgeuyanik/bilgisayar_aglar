import math
import networkx as nx

class CostCalculator:
    """
    Proje Dok�man� B�l�m 3'teki metrikleri hesaplar.
    """

    def __init__(self, G, w_delay=0.33, w_reliability=0.33, w_resource=0.33):
        self.G = G
        # A��rl�klar� normalize et (Toplam� 1 olacak �ekilde)
        total_w = w_delay + w_reliability + w_resource
        self.w_delay = w_delay / total_w
        self.w_rel = w_reliability / total_w
        self.w_res = w_resource / total_w

    def calculate_path_metrics(self, path, required_bandwidth_mbps=0):
        """
        Bir yolun Gecikme, G�venilirlik ve Kaynak Maliyetini hesaplar.
        required_bandwidth_mbps: Yolun taşıması gereken minimum bant genişliği (B).
        D�n��: (total_delay, reliability_cost, resource_cost)
        """
        # Yol bo�sa veya ge�ersizse sonsuz d�nd�r
        if not path or len(path) < 2:
             return float('inf'), float('inf'), float('inf')

        total_delay = 0
        reliability_cost = 0
        resource_cost = 0

        # --- 1. D���m (Node) Maliyetleri ---
        # PDF Madde 3.1'e g�re: Kaynak (S) ve Hedef (D) i�lem s�releri hari� tutulur.
        # path[0] -> Kaynak, path[-1] -> Hedef
        
        for i, node_id in enumerate(path):
            node_data = self.G.nodes[node_id]

            # Gecikme: Sadece ara d���mler i�in ekle
            if i != 0 and i != len(path) - 1:
                total_delay += node_data.get('s_ms', 0)

            # G�venilirlik: T�m d���mler (S ve D dahil) ayakta olmal�
            r_node = node_data.get('r_node', 0.99)
            if r_node > 0:
                reliability_cost += -math.log(r_node)
            else:
                reliability_cost += 100 # Ceza puan�

        # --- 2. Ba�lant� (Link) Maliyetleri ---
        for i in range(len(path) - 1):
            u, v = path[i], path[i+1]

            # E�er haritada b�yle bir ba� yoksa yol ge�ersizdir
            if not self.G.has_edge(u, v):
                return float('inf'), float('inf'), float('inf')

            edge_data = self.G.edges[u, v]
            bw = edge_data.get('capacity_mbps', 100)

            #Talep Edilen Bant Genişliği (B) Kontrolü
            if required_bandwidth_mbps > 0 and required_bandwidth_mbps > bw:
                 return float('inf'), float('inf'), float('inf')

            # Link Gecikmesi [cite: 42]
            total_delay += edge_data.get('delay_ms', 0)

            # Link G�venilirli�i [cite: 49] (Logaritmik toplama d�n��t�r�ld�)
            r_link = edge_data.get('r_link', 0.99)
            if r_link > 0:
                reliability_cost += -math.log(r_link)
            else:
                reliability_cost += 100

            # Kaynak Maliyeti (1 Gbps / Bandwidth) [cite: 57]
            bw = edge_data.get('capacity_mbps', 100)
            if bw > 0:
                resource_cost += (1000.0 / bw)
            else:
                resource_cost += 1000 # Bant geni�li�i 0 ise b�y�k ceza

        return total_delay, reliability_cost, resource_cost

    def calculate_total_fitness(self, path, required_bandwidth_mbps=0):
        """
        A��rl�kl� Toplam Y�ntemi ile tek bir skor �retir.
        Daha D���K puan = Daha �Y� yol.
        """
        d, r, res = self.calculate_path_metrics(path, required_bandwidth_mbps)

        # E�er yol ge�ersizse (sonsuz d�nd�yse)
        if d == float('inf'):
            return float('inf')

        # Form�l: W_delay * Delay + W_rel * Rel_Cost + W_res * Res_Cost [cite: 66-68]
        total_cost = (self.w_delay * d) + \
                     (self.w_rel * r) + \
                     (self.w_res * res)

        return total_cost