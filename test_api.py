import unittest
from fastapi.testclient import TestClient
from app import app

class TestAPI(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
    def test_health(self):
        self.assertEqual(self.client.get("/health").status_code,200)
    def test_valid(self):
        r=self.client.post("/predict",json={"smiles":"c1ccccc1"})
        self.assertEqual(r.status_code,200,r.text)
        d=r.json()
        self.assertIn(d["classe_predite"],[0,1])
        self.assertTrue(0<=d["score_modele_classe_positive"]<=1)
    def test_invalid(self):
        self.assertEqual(self.client.post("/predict",json={"smiles":"not_a_smiles"}).status_code,422)
    def test_multifragment(self):
        self.assertEqual(self.client.post("/predict",json={"smiles":"CCO.CCC"}).status_code,422)
    def test_home(self):
        self.assertEqual(self.client.get("/").status_code,200)
if __name__=="__main__":
    unittest.main()
