[📝] 正在生成管理后台...
app = FastAPI(
@app.get("/", response_class=HTMLResponse) 
async def dashboard(): return "^<html^><body style='font-family:Microsoft YaHei;background:#f5f7fa;padding:40px;'^><h1 style='color:#3370ff;'^>🦐 小虾管理后台^</h1^><p^>状态：^<b style='color:green;'^>运行中^</b^>^</p^><p^>响应时间：^<b^>^<500ms^</b^>^</p^></body^></html^>" 
if __name__ == "__main__": uvicorn.run(app, host="0.0.0.0", port=8001) 
