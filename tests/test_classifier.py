import unittest
import json
import sys
import os

# Adicionar o diretório pai ao path para importar o app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, EmailClassifier

class TestEmailClassifier(unittest.TestCase):
    
    def setUp(self):
        """Configurar testes"""
        self.app = app.test_client()
        self.app.testing = True
        self.classifier = EmailClassifier()
    
    def test_productive_email_classification(self):
        """Testar classificação de email produtivo"""
        productive_email = """
        Prezados,
        
        Gostaria de verificar o status da minha solicitação de cartão de crédito
        protocolo #12345. Já faz duas semanas e não recebi retorno.
        
        Preciso desta informação urgentemente.
        
        Atenciosamente,
        João Silva
        """
        
        result = self.classifier.classify_email(productive_email)
        
        self.assertEqual(result['classification'], 'produtivo')
        self.assertGreater(result['confidence'], 70)
        self.assertGreater(result['productive_score'], 0)
        print(f"✅ Email produtivo classificado com {result['confidence']}% de confiança")
    
    def test_unproductive_email_classification(self):
        """Testar classificação de email improdutivo"""
        unproductive_email = """
        Olá equipe!
        
        Muito obrigado pelo excelente atendimento que recebi hoje.
        Vocês são fantásticos! Parabéns por todo o trabalho.
        
        Feliz Natal para todos!
        
        Abraços,
        Maria Santos
        """
        
        result = self.classifier.classify_email(unproductive_email)
        
        self.assertEqual(result['classification'], 'improdutivo')
        self.assertGreater(result['confidence'], 70)
        self.assertGreater(result['unproductive_score'], 0)
        print(f"✅ Email improdutivo classificado com {result['confidence']}% de confiança")
    
    def test_api_classify_endpoint(self):
        """Testar endpoint /classify"""
        data = {
            'email_content': 'Preciso de ajuda com minha conta. Há um erro no sistema.'
        }
        
        response = self.app.post('/classify',
                               data=json.dumps(data),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        
        result = json.loads(response.data)
        self.assertIn('classification', result)
        self.assertIn('confidence', result)
        self.assertIn('suggested_response', result)
        print(f"✅ API /classify funcionando: {result['classification']}")
    
    def test_api_health_endpoint(self):
        """Testar endpoint /health"""
        response = self.app.get('/health')
        
        self.assertEqual(response.status_code, 200)
        
        result = json.loads(response.data)
        self.assertEqual(result['status'], 'healthy')
        print("✅ Endpoint /health funcionando")
    
    def test_empty_email_content(self):
        """Testar email vazio"""
        data = {'email_content': ''}
        
        response = self.app.post('/classify',
                               data=json.dumps(data),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
        print("✅ Validação de email vazio funcionando")
    
    def test_missing_email_content(self):
        """Testar requisição sem email_content"""
        data = {}
        
        response = self.app.post('/classify',
                               data=json.dumps(data),
                               content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
        print("✅ Validação de campo obrigatório funcionando")
    
    def test_response_generation(self):
        """Testar geração de respostas"""
        productive_response = self.classifier.generate_response('produtivo')
        unproductive_response = self.classifier.generate_response('improdutivo')
        
        self.assertIsInstance(productive_response, str)
        self.assertIsInstance(unproductive_response, str)
        self.assertGreater(len(productive_response), 50)
        self.assertGreater(len(unproductive_response), 50)
        print("✅ Geração de respostas funcionando")
    
    def test_text_preprocessing(self):
        """Testar pré-processamento de texto"""
        text = "Olá! Como está? Preciso de ajuda... 123"
        processed = self.classifier.preprocess_text(text)
        
        # Deve estar em minúsculas
        self.assertEqual(processed, processed.lower())
        # Não deve conter números
        self.assertNotIn('123', processed)
        # Deve conter as palavras principais
        self.assertIn('preciso', processed)
        self.assertIn('ajuda', processed)
        print("✅ Pré-processamento de texto funcionando")

    def test_multiple_classifications(self):
        """Testar múltiplas classificações para garantir consistência"""
        test_cases = [
            ("Gostaria de saber sobre meu empréstimo protocolo 12345", "produtivo"),
            ("Obrigado pelo atendimento, vocês são ótimos!", "improdutivo"),
            ("Estou com problema no sistema, preciso de ajuda urgente", "produtivo"),
            ("Feliz aniversário para toda a equipe!", "improdutivo"),
        ]
        
        for email, expected in test_cases:
            result = self.classifier.classify_email(email)
            self.assertEqual(result['classification'], expected)
            print(f"✅ '{email[:30]}...' → {result['classification']} ({result['confidence']}%)")

if __name__ == '__main__':
    print("🚀 Iniciando testes do Email Classifier...")
    print("="*60)
    
    # Executar testes com verbosidade
    unittest.main(argv=[''], verbosity=2, exit=False)
    
    print("="*60)
    print("✅ Todos os testes concluídos!")