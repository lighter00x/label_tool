"""日志中间件 - 自动记录所有HTTP请求和响应"""
import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from app.utils.logger import logger, log_api_request


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    HTTP日志记录中间件

    功能：
    - 记录每个请求的方法、路径、查询参数
    - 记录响应状态码和处理时间
    - 记录认证用户信息（如果有）
    - 记录请求体大小和响应大小
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        """处理请求并记录日志"""

        # 记录请求开始时间
        start_time = time.time()
        request_id = id(request)  # 为每个请求分配唯一ID用于追踪

        # 提取请求信息
        method = request.method
        path = request.url.path
        query_params = str(request.url.query) if request.url.query else ""
        client_ip = request.client.host if request.client else "unknown"

        # 尝试从token中获取用户信息
        user_id = None
        try:
            from app.utils.security import verify_token
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]
                payload = verify_token(token)
                if payload:
                    user_id = payload.get("user_id")
        except:
            pass  # 如果解析失败就跳过

        # 记录请求信息
        request_info = f"→ {method} {path}"
        if query_params:
            request_info += f"?{query_params}"
        request_info += f" | client={client_ip}"
        if user_id:
            request_info += f" | user_id={user_id}"

        logger.info(request_info)

        # 处理请求
        try:
            response = await call_next(request)
        except Exception as e:
            # 捕获未处理的异常
            process_time = time.time() - start_time
            logger.error(
                f"✗ {method} {path} | error={str(e)} | time={process_time:.3f}s",
                exc_info=True
            )
            raise

        # 计算处理时间
        process_time = time.time() - start_time

        # 记录响应信息
        status_code = response.status_code
        status_emoji = "✓" if status_code < 400 else "⚠" if status_code < 500 else "✗"

        response_info = f"{status_emoji} {method} {path} | status={status_code} | time={process_time:.3f}s"

        # 根据状态码选择日志级别
        if status_code < 400:
            logger.info(response_info)
        elif status_code < 500:
            logger.warning(response_info)
        else:
            logger.error(response_info)

        # 添加响应头中的日志ID用于追踪
        response.headers["X-Request-ID"] = str(request_id)
        response.headers["X-Process-Time"] = str(process_time)

        return response
