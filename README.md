# Product Importer - Acme Inc.

A scalable web application for importing and managing large product catalogs (up to 500,000 records) with webhook support for event notifications.

## 🎯 Features

### Story 1 - File Upload via UI
- ✅ Upload CSV files up to 500,000 products through a clean, intuitive interface
- ✅ Real-time progress indicator with percentage and progress bar
- ✅ Automatic duplicate handling with case-insensitive SKU matching
- ✅ Unique SKU enforcement across all records
- ✅ Active/Inactive product status support
- ✅ Optimized for large file handling without timeouts

### Story 1A - Upload Progress Visibility
- ✅ Real-time progress updates during file processing
- ✅ Visual progress bar with percentage completion
- ✅ Status messages ("Parsing CSV", "Validating", "Import Complete")
- ✅ Clear error messages with retry option on failure
- ✅ Polling-based progress tracking (no WebSocket complexity)

### Story 2 - Product Management UI
- ✅ View, create, update, and delete products from web interface
- ✅ Filter by SKU, name, active status, or description
- ✅ Paginated product list with navigation controls
- ✅ Inline editing with modal forms
- ✅ Deletion with confirmation step
- ✅ Clean, minimalist Bootstrap-based design

### Story 3 - Bulk Delete from UI
- ✅ Delete all products directly from the UI
- ✅ Double confirmation dialog for safety
- ✅ Success/failure notifications
- ✅ Responsive with visual feedback

### Story 4 - Webhook Configuration via UI
- ✅ Configure and manage multiple webhooks
- ✅ Add, edit, test, and delete webhooks
- ✅ Display webhook URLs, event types, and enable/disable status
- ✅ Visual confirmation of test triggers (response code, response time)
- ✅ Asynchronous webhook processing (non-blocking)

## 🛠️ Tech Stack

### Backend
- **Web Framework**: FastAPI (Python)
- **Asynchronous Tasks**: Celery with Redis broker
- **ORM**: SQLAlchemy
- **Database**: PostgreSQL
- **Deployment**: Render (PaaS with Blueprint)

### Frontend
- **Framework**: Vanilla JavaScript with Bootstrap 5
- **Design**: Minimalist, responsive UI
- **API Communication**: Fetch API with polling

## 🏗️ Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Frontend  │────▶│  FastAPI    │────▶│ PostgreSQL  │
│  (Static)   │     │   (Web)     │     │  Database   │
└─────────────┘     └─────────────┘     └─────────────┘
                           │                    
                           ▼                    
                    ┌─────────────┐            
                    │   Redis     │            
                    │  (Broker)   │            
                    └─────────────┘            
                           │                    
                           ▼                    
                    ┌─────────────┐            
                    │   Celery    │            
                    │  (Worker)   │            
                    └─────────────┘            
```

## 📁 Project Structure

```
Product_Importer/
├── backend/
│   ├── app/
│   │   ├── models/          # SQLAlchemy models
│   │   │   ├── product.py   # Product model with case-insensitive SKU
│   │   │   └── webhook.py   # Webhook model
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── routers/         # API endpoints
│   │   │   ├── products.py  # Product CRUD
│   │   │   ├── webhooks.py  # Webhook CRUD
│   │   │   └── upload.py    # CSV upload & status
│   │   ├── tasks/           # Celery tasks
│   │   │   └── celery_app.py # CSV processing task
│   │   ├── database.py      # Database configuration
│   │   └── main.py          # FastAPI app
│   ├── alembic/             # Database migrations
│   ├── requirements.txt     # Python dependencies
│   ├── Dockerfile           # Container definition
│   ├── docker-compose.yml   # Local development setup
│   └── render.yaml          # Render deployment blueprint
├── frontend/
│   ├── index.html           # Main UI
│   ├── css/
│   │   └── style.css        # Custom styles
│   └── js/
│       ├── config.js        # API configuration
│       └── app.js           # Application logic
└── products.csv             # Sample data (500k records)
```

## 🚀 Quick Start

### Local Development

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd Product_Importer
   ```

2. **Start the backend with Docker Compose**
   ```bash
   cd backend
   docker-compose up -d
   ```

   This starts:
   - FastAPI web server on `http://localhost:8000`
   - PostgreSQL on port `5432`
   - Redis on port `6379`
   - Celery worker for background processing

3. **Run database migrations**
   ```bash
   docker-compose exec web alembic upgrade head
   ```

4. **Serve the frontend**
   ```bash
   cd ../frontend
   # Use any static file server, e.g.:
   python3 -m http.server 3000
   ```

   Open `http://localhost:3000` in your browser

5. **Access API docs**
   - Swagger UI: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`

### Testing the Upload

1. Navigate to the "Upload CSV" tab
2. Select your CSV file (up to 500,000 records)
3. Click "Upload and Process"
4. Watch the real-time progress bar
5. Once complete, view products in the "Products" tab

### CSV Format

Your CSV should have the following columns:
```csv
sku,name,description,is_active
ABC123,Product Name,Product description here,true
XYZ789,Another Product,Another description,false
```

## 📦 Deployment

### Deploy to Render

1. **Push to Git**
   ```bash
   git add .
   git commit -m "Initial commit"
   git push origin main
   ```

2. **Deploy Backend**
   - Go to [Render Dashboard](https://dashboard.render.com/)
   - Create New → Blueprint Instance
   - Connect your repository
   - Set root directory to `/backend`
   - Review and deploy

3. **Deploy Frontend**
   - Create New → Static Site
   - Connect your repository
   - Set root directory to `/frontend`
   - Build command: (leave empty)
   - Publish directory: `/frontend`

4. **Update Configuration**
   - After deployment, copy your backend URL
   - Update `frontend/js/config.js` with the backend URL
   - Commit and push changes

### Environment Variables

Backend automatically receives from Render Blueprint:
- `DATABASE_URL` - PostgreSQL connection string
- `CELERY_BROKER_URL` - Redis connection string
- `CELERY_RESULT_BACKEND` - Redis connection string

## 🔑 Key Implementation Details

### Handling 500k Records Without Timeout

The application uses **asynchronous task processing** to avoid HTTP timeouts:

1. **Upload endpoint** returns immediately with a `task_id`
2. **Celery worker** processes CSV in the background
3. **Frontend polls** status endpoint every 2 seconds
4. **Progress updates** stored in Redis for real-time tracking

### Efficient Upsert Strategy

Using PostgreSQL's `ON CONFLICT` for batch upserts:

```python
stmt = insert(Product).values(batch)
stmt = stmt.on_conflict_do_update(
    index_elements=['sku'],
    set_={
        'name': stmt.excluded.name,
        'description': stmt.excluded.description,
        'is_active': stmt.excluded.is_active,
    }
)
```

This is **10-100x faster** than checking existence and updating in a loop.

### Case-Insensitive SKU

Products use a functional index for case-insensitive SKU lookups:

```python
Index('idx_sku_lower', func.lower(sku), unique=True)
```

All SKUs are stored in lowercase to ensure uniqueness.

## 🧪 Testing

### Generate Test Data

Create a large CSV for testing:

```python
import csv

with open('products.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['sku', 'name', 'description', 'is_active'])
    for i in range(500000):
        writer.writerow([
            f'SKU{i:06d}',
            f'Product {i}',
            f'Description for product {i}',
            'true' if i % 2 == 0 else 'false'
        ])
```

### API Testing

Use the built-in Swagger UI at `/docs` to test all endpoints:
- Product CRUD operations
- Webhook configuration
- File upload and status checking

## 📊 API Endpoints

### Products
- `GET /products` - List products (with filters and pagination)
- `POST /products` - Create product
- `GET /products/{id}` - Get product by ID
- `PUT /products/{id}` - Update product
- `DELETE /products/{id}` - Delete product
- `DELETE /products` - Delete all products

### Webhooks
- `GET /webhooks` - List all webhooks
- `POST /webhooks` - Create webhook
- `GET /webhooks/{id}` - Get webhook by ID
- `PUT /webhooks/{id}` - Update webhook
- `DELETE /webhooks/{id}` - Delete webhook
- `POST /webhooks/{id}/test` - Test webhook

### Upload
- `POST /upload` - Upload CSV file
- `GET /upload/status/{task_id}` - Get processing status

## 🎯 Design Decisions

### Why FastAPI?
- High performance (comparable to Node.js and Go)
- Automatic OpenAPI documentation
- Native async support
- Type safety with Pydantic

### Why Celery?
- Industry-standard for Python async tasks
- Built-in retry mechanisms
- Scalable worker pools
- Progress tracking support

### Why Polling instead of WebSockets?
- Simpler implementation
- No connection management complexity
- Works with any static hosting
- Good enough for 2-second update intervals

### Why Separate Frontend/Backend?
- Independent scaling
- Simpler deployment
- Better separation of concerns
- Frontend can be served from CDN

## 🐛 Troubleshooting

### Upload fails immediately
- Check file is CSV format
- Verify backend is running and accessible
- Check browser console for errors

### Progress bar stuck
- Celery worker may not be running
- Check Redis connection
- View worker logs: `docker-compose logs worker`

### Products not loading
- Database may not be initialized
- Run migrations: `docker-compose exec web alembic upgrade head`
- Check API connection indicator in navbar

### Webhook test fails
- Verify webhook URL is accessible
- Check if URL requires authentication
- View network tab for actual error

## 📝 Commit History

This project follows atomic commits with clear messages:
- `Initial project structure`
- `Add database models with case-insensitive SKU`
- `Implement CSV upload with Celery task`
- `Add product CRUD endpoints`
- `Implement webhook management`
- `Create frontend UI with progress tracking`
- `Add Docker and deployment configuration`
- `Complete documentation and README`

## 📄 License

This project is created as a technical assessment for Acme Inc.

## 👤 Author

Built with ❤️ using GitHub Copilot as my AI pair programmer.
