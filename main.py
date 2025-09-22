from langchain_ollama import OllamaEmbeddings
from langchain_ollama.llms import OllamaLLM
from langchain_core.documents import Document
from langchain_pinecone import PineconeVectorStore
from langchain_core.prompts import ChatPromptTemplate
from langchain.text_splitter import RecursiveCharacterTextSplitter
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX = os.getenv("PINECONE_INDEX")

def load_english_text():
    """Load your english.txt file"""
    file_path = "data/english.txt"
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        print(f"✅ Loaded english.txt: {len(content)} characters")
        return content
    except FileNotFoundError:
        print("❌ File not found: data/english.txt")
        print("Make sure the file exists in the data/ folder")
        return None
    except Exception as e:
        print(f"❌ Error loading file: {str(e)}")
        return None

def create_vector_store():
    """Create vector store from your english.txt"""
    
    if not PINECONE_API_KEY:
        print("❌ Error: PINECONE_API_KEY not found!")
        return None
    
    # Load the text
    content = load_english_text()
    if not content:
        return None
    
    # Smart text splitting - good for English text
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,          # Size of each chunk
        chunk_overlap=150,        # Overlap between chunks
        separators=["\n\n", "\n", ". ", " ", ""]  # Split priorities
    )
    
    chunks = text_splitter.split_text(content)
    
    # Create documents
    documents = []
    for i, chunk in enumerate(chunks):
        # Get first few words as title
        first_line = chunk.split('\n')[0][:60] + "..." if len(chunk.split('\n')[0]) > 60 else chunk.split('\n')[0]
        
        document = Document(
            page_content=chunk,
            metadata={
                "source": "data/english.txt",
                "chunk_id": i,
                "title": first_line,
                "word_count": len(chunk.split())
            },
            id=f"chunk_{i}",
        )
        documents.append(document)
    
    print(f"✅ Created {len(documents)} text chunks")
    
    # Initialize embeddings
    embeddings = OllamaEmbeddings(model="mxbai-embed-large")
    
    # Create vector store
    try:
        vector_store = PineconeVectorStore.from_documents(
            documents, 
            embeddings, 
            index_name=PINECONE_INDEX
        )
        print("✅ Vector store created successfully!")
        return vector_store
    except Exception as e:
        print(f"❌ Error creating vector store: {str(e)}")
        return None

def main():
    """Main Q&A function for your English text"""
    
    print("🔄 Loading English Text Q&A System...")
    print("="*50)
    
    # Create vector store
    vector_store = create_vector_store()
    if not vector_store:
        return
    
    # Initialize model
    model = OllamaLLM(model="llama3.2")
    
    # Create prompt template
    template = """
You are an expert assistant helping answer questions about an English text document.

Here are relevant sections from the text:
{context}

Question: {question}

Please provide a detailed answer based on the text sections above. If the answer isn't in the provided text, please say so.
Answer:"""
    
    prompt = ChatPromptTemplate.from_template(template)
    chain = prompt | model
    
    # Create retriever
    retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 3}  # Get top 3 most relevant chunks
    )
    
    print("✅ System ready!")
    print("\n📖 Ask questions about your English text")
    print("Type 'q' to quit")
    print("="*50)
    
    # Q&A Loop
    while True:
        print("\n" + "-"*30)
        question = input("❓ Your question: ").strip()
        
        if question.lower() in ['q', 'quit', 'exit']:
            print("\n👋 Goodbye!")
            break
            
        if not question:
            print("Please enter a question!")
            continue
            
        try:
            print("\n🔍 Searching text...")
            context = retriever.invoke(question)
            
            # Show what sections were found (optional - you can remove this)
            print(f"📄 Found {len(context)} relevant sections")
            
            # Get answer
            result = chain.invoke({"context": context, "question": question})
            print(f"\n🤖 Answer:\n{result}")
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            print("Please try again with a different question.")

if __name__ == "__main__":
    main()


# Quick setup checklist:
"""
✅ 1. Make sure data/english.txt exists
✅ 2. Have PINECONE_API_KEY in your .env file  
✅ 3. Install: pip install langchain-ollama langchain-core langchain-pinecone python-dotenv
✅ 4. Run: python3 simple_english_qa.py
"""
