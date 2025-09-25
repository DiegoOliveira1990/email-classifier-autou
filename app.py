# app.py - Backend Flask para classificação de emails
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import os
import re
import string
import pickle
from datetime import datetime
import logging
from werkzeug.utils import secure_filename
import PyPDF2
from io import BytesIO

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Inicializar Flask
app = Flask(__name__)
CORS(app)  # Permitir requisições cross-origin

# Configurações
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf'}

# Criar pasta de uploads se não existir
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

class EmailClassifier:
    def __init__(self):
        self.productive_keywords = [
            'solicitação', 'problema', 'erro', 'ajuda', 'status', 'protocolo', 
            'dúvida', 'urgente', 'suporte', 'dificuldade', 'questão', 'pendente',
            'documentação', 'análise', 'processo', 'atendimento', 'resolução',
            'informação', 'esclarecimento', 'verificar', 'confirmar', 'consulta'
        ]
        
        self.unproductive_keywords = [
            'obrigado', 'agradecimento', 'feliz', 'natal', 'parabéns', 'gratidão',
            'admiração', 'felicitações', 'ano novo', 'próspero', 'sucesso',
            'agradece', 'reconhecimento', 'elogio', 'cordial', 'abraços'
        ]
        
        self.productive_responses = [
            """Prezado(a) cliente,

Recebemos sua solicitação e nossa equipe já iniciou a análise do seu caso.

Você receberá uma resposta detalhada em até 2 dias úteis. Caso seja necessário algum documento adicional, entraremos em contato através dos dados cadastrados.

Para acompanhar o andamento, utilize nosso portal online ou entre em contato pelo telefone 0800-123-4567.

Atenciosamente,
Equipe de Atendimento""",

            """Olá,

Obrigado por entrar em contato conosco. Sua mensagem foi recebida e direcionada para o setor responsável.

Nossa equipe especializada analisará sua solicitação e retornará em breve com uma resposta completa.

Enquanto isso, você pode acompanhar o status através do nosso aplicativo ou site.

Cordialmente,
Central de Relacionamento""",

            """Caro cliente,

Sua solicitação foi registrada em nosso sistema com sucesso.

Estamos analisando sua demanda e retornaremos com uma posição em até 48 horas úteis.

Em caso de dúvidas, nossa central de atendimento está disponível de segunda a sexta, das 8h às 18h.

Atenciosamente,
Equipe de Suporte"""
        ]
        
        self.unproductive_responses = [
            """Prezado(a) cliente,

Muito obrigado pela sua mensagem carinhosa! É um prazer tê-lo(a) como nosso cliente.

Feedback como o seu nos motiva a continuar oferecendo sempre o melhor atendimento.

Estamos sempre à disposição para qualquer necessidade.

Com gratidão,
Equipe de Relacionamento""",

            """Olá!

Que alegria receber sua mensagem! Agradecemos imensamente pelas palavras gentis.

Nossa equipe fica muito feliz em saber que conseguimos proporcionar uma boa experiência.

Continuamos à disposição sempre que precisar.

Abraços,
Time de Atendimento""",

            """Caro cliente,

Ficamos emocionados com suas palavras de reconhecimento!

É cliente como você que nos inspira a dar sempre o nosso melhor.

Muito obrigado pela confiança e pelo carinho demonstrado.

Cordialmente,
Equipe Comercial"""
        ]
    
    def preprocess_text(self, text):
        """Pré-processamento do texto"""
        # Converter para minúsculas
        text = text.lower()
        
        # Remover caracteres especiais e números
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\d+', '', text)
        
        # Remover espaços extras
        text = ' '.join(text.split())
        
        return text
    
    def classify_email(self, email_content):
        """Classificar email como produtivo ou improdutivo"""
        processed_text = self.preprocess_text(email_content)
        
        # Contar palavras-chave
        productive_score = sum(1 for keyword in self.productive_keywords 
                             if keyword in processed_text)
        unproductive_score = sum(1 for keyword in self.unproductive_keywords 
                               if keyword in processed_text)
        
        # Análise adicional de contexto
        # Verificar se há pedidos de ação
        action_words = ['preciso', 'gostaria', 'solicito', 'peço', 'pode', 'consegue']
        action_score = sum(1 for word in action_words if word in processed_text)
        
        # Verificar interrogações (indicam dúvidas)
        question_score = email_content.count('?')
        
        # Score final
        total_productive = productive_score + action_score + question_score
        total_unproductive = unproductive_score
        
        # Determinar classificação
        if total_productive > total_unproductive:
            classification = 'produtivo'
            confidence = min(95, max(65, (total_productive / max(1, total_unproductive)) * 30 + 50))
        elif total_unproductive > total_productive:
            classification = 'improdutivo'
            confidence = min(95, max(65, (total_unproductive / max(1, total_productive)) * 30 + 50))
        else:
            # Em caso de empate, considerar o contexto geral
            if any(word in processed_text for word in ['obrigado', 'agradece', 'feliz']):
                classification = 'improdutivo'
            else:
                classification = 'produtivo'
            confidence = 60
        
        return {
            'classification': classification,
            'confidence': round(confidence, 1),
            'productive_score': total_productive,
            'unproductive_score': total_unproductive
        }
    
    def generate_response(self, classification):
        """Gerar resposta automática baseada na classificação"""
        import random
        
        if classification == 'produtivo':
            return random.choice(self.productive_responses)
        else:
            return random.choice(self.unproductive_responses)

# Instanciar classificador
classifier = EmailClassifier()

def allowed_file(filename):
    """Verificar se o arquivo tem extensão permitida"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(file_content):
    """Extrair texto de arquivo PDF"""
    try:
        pdf_file = BytesIO(file_content)
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        text = ''
        
        for page_num in range(len(pdf_reader.pages)):
            page = pdf_reader.pages[page_num]
            text += page.extract_text()
        
        return text
    except Exception as e:
        logger.error(f"Erro ao extrair texto do PDF: {e}")
        return None

@app.route('/')
def index():
    """Página inicial com interface web"""
    # Aqui você pode retornar o HTML da interface ou redirecionar
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Email Classifier API</title>
        <style>
            body { font-family: Arial, sans-serif; padding: 40px; background: #f5f5f5; }
            .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); }
            h1 { color: #333; text-align: center; }
            .endpoint { background: #f8f9fa; padding: 20px; margin: 15px 0; border-radius: 8px; border-left: 4px solid #007bff; }
            code { background: #e9ecef; padding: 2px 8px; border-radius: 4px; font-family: monospace; }
            .method { color: #28a745; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>📧 Email Classifier API</h1>
            <p>API para classificação inteligente de emails usando IA</p>
            
            <div class="endpoint">
                <h3><span class="method">POST</span> /classify</h3>
                <p>Classifica um email como produtivo ou improdutivo</p>
                <p><strong>Body JSON:</strong></p>
                <code>{"email_content": "Seu texto aqui"}</code>
            </div>
            
            <div class="endpoint">
                <h3><span class="method">POST</span> /classify-file</h3>
                <p>Classifica um email a partir de arquivo (.txt ou .pdf)</p>
                <p><strong>Form Data:</strong></p>
                <code>file: [arquivo]</code>
            </div>
            
            <div class="endpoint">
                <h3><span class="method">GET</span> /health</h3>
                <p>Verifica status da API</p>
            </div>
            
            <p style="text-align: center; margin-top: 40px; color: #666;">
                Desenvolvido para o desafio AutoU
            </p>
        </div>
    </body>
    </html>
    """

@app.route('/health', methods=['GET'])
def health_check():
    """Verificar status da API"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

@app.route('/classify', methods=['POST'])
def classify_email():
    """Endpoint para classificar email via JSON"""
    try:
        data = request.get_json()
        
        if not data or 'email_content' not in data:
            return jsonify({
                'error': 'Campo email_content é obrigatório'
            }), 400
        
        email_content = data['email_content']
        
        if not email_content.strip():
            return jsonify({
                'error': 'Conteúdo do email não pode estar vazio'
            }), 400
        
        # Classificar email
        result = classifier.classify_email(email_content)
        
        # Gerar resposta automática
        suggested_response = classifier.generate_response(result['classification'])
        
        # Log da operação
        logger.info(f"Email classificado como: {result['classification']} com {result['confidence']}% de confiança")
        
        return jsonify({
            'classification': result['classification'],
            'confidence': result['confidence'],
            'suggested_response': suggested_response,
            'analysis': {
                'productive_indicators': result['productive_score'],
                'unproductive_indicators': result['unproductive_score']
            },
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        logger.error(f"Erro na classificação: {e}")
        return jsonify({
            'error': 'Erro interno do servidor'
        }), 500

@app.route('/classify-file', methods=['POST'])
def classify_file():
    """Endpoint para classificar email via upload de arquivo"""
    try:
        if 'file' not in request.files:
            return jsonify({
                'error': 'Nenhum arquivo enviado'
            }), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({
                'error': 'Nenhum arquivo selecionado'
            }), 400
        
        if not allowed_file(file.filename):
            return jsonify({
                'error': 'Formato de arquivo não suportado. Use .txt ou .pdf'
            }), 400
        
        # Ler conteúdo do arquivo
        filename = secure_filename(file.filename)
        file_content = file.read()
        
        # Extrair texto baseado no tipo de arquivo
        if filename.lower().endswith('.pdf'):
            email_content = extract_text_from_pdf(file_content)
            if email_content is None:
                return jsonify({
                    'error': 'Erro ao processar arquivo PDF'
                }), 400
        else:  # .txt
            try:
                email_content = file_content.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    email_content = file_content.decode('latin-1')
                except:
                    return jsonify({
                        'error': 'Erro ao decodificar arquivo de texto'
                    }), 400
        
        if not email_content.strip():
            return jsonify({
                'error': 'Arquivo está vazio ou não foi possível extrair texto'
            }), 400
        
        # Classificar email
        result = classifier.classify_email(email_content)
        
        # Gerar resposta automática
        suggested_response = classifier.generate_response(result['classification'])
        
        # Log da operação
        logger.info(f"Arquivo {filename} classificado como: {result['classification']} com {result['confidence']}% de confiança")
        
        return jsonify({
            'filename': filename,
            'classification': result['classification'],
            'confidence': result['confidence'],
            'suggested_response': suggested_response,
            'content_preview': email_content[:200] + '...' if len(email_content) > 200 else email_content,
            'analysis': {
                'productive_indicators': result['productive_score'],
                'unproductive_indicators': result['unproductive_score']
            },
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        logger.error(f"Erro no processamento de arquivo: {e}")
        return jsonify({
            'error': 'Erro interno do servidor'
        }), 500

@app.route('/examples', methods=['GET'])
def get_examples():
    """Retornar exemplos de emails para teste"""
    examples = {
        'produtivos': [
            {
                'title': 'Solicitação de Status',
                'content': """Prezados,

Espero que estejam bem. Venho por meio deste email solicitar informações sobre o andamento da minha solicitação de cartão de crédito, protocolo #45678, enviada há aproximadamente 15 dias.

Até o momento não recebi nenhum retorno sobre a análise e gostaria de saber se há algum documento pendente ou se preciso comparecer à agência.

Agradeço a atenção e aguardo retorno.

Atenciosamente,
Maria Santos
CPF: 123.456.789-00"""
            },
            {
                'title': 'Problema Técnico',
                'content': """Bom dia,

Estou enfrentando problemas para acessar minha conta no internet banking desde ontem. Quando tento fazer login, o sistema apresenta erro 403 e não permite o acesso.

Já tentei:
- Limpar cache do navegador
- Usar navegador diferente
- Resetar senha

O problema persiste. Poderiam me ajudar a resolver esta questão urgentemente? Preciso fazer algumas transferências importantes.

Dados da conta: Agência 1234, Conta 56789-0

Aguardo retorno,
Carlos Oliveira"""
            }
        ],
        'improdutivos': [
            {
                'title': 'Agradecimento',
                'content': """Olá pessoal da equipe!

Venho através deste email expressar minha gratidão pelo excelente atendimento que recebi na agência da Rua das Flores hoje pela manhã.

A funcionária Ana foi extremamente atenciosa, paciente e me ajudou com todas as dúvidas sobre os novos produtos de investimento. O profissionalismo e cordialidade dela realmente fizeram a diferença na minha experiência como cliente.

Parabéns pela equipe dedicada que vocês têm!

Com admiração,
Roberto Silva"""
            },
            {
                'title': 'Felicitação',
                'content': """Prezados colegas e parceiros,

Com o final do ano se aproximando, gostaria de aproveitar este momento para desejar a todos um Feliz Natal repleto de alegria, paz e união familiar.

Que o ano de 2024 seja próspero para todos nós, cheio de novas oportunidades, conquistas e muitas realizações pessoais e profissionais.

Obrigado por fazerem parte desta jornada e por tornarem nosso ambiente de trabalho ainda melhor.

Feliz Natal e Próspero Ano Novo!

Abraços,
Fernanda Costa"""
            }
        ]
    }
    
    return jsonify(examples)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('FLASK_ENV') == 'development'
    
    app.run(host='0.0.0.0', port=port, debug=debug_mode)