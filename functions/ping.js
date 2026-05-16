// 진단용 — Pages Functions 라우팅이 살아있는지 확인
export function onRequest(context) {
  return new Response(
    JSON.stringify({
      ok: true,
      message: "pong",
      method: context.request.method,
      time: new Date().toISOString(),
    }),
    {
      status: 200,
      headers: { "Content-Type": "application/json; charset=utf-8" },
    }
  );
}
