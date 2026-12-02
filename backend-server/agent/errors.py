from flask import jsonify

class ApiError(Exception):
    '''One error shape for every agent-facing endpoint.

    `code` is stable and meant for programs, `message` is for a person or a model,
    `retryable` says whether the same request could work later, and `hint` says what to do next.
    '''
    def __init__(self,status,code,message,retryable=False,hint=None,headers=None,**extra):
        super().__init__(message)
        self.status=status
        self.code=code
        self.message=message
        self.retryable=retryable
        self.hint=hint
        self.headers=headers or {}
        self.extra=extra

    def body(self):
        error={'code':self.code,'message':self.message,'retryable':self.retryable}
        if self.hint:
            error['hint']=self.hint
        error.update(self.extra)
        return {'error':error}

    def response(self):
        response=jsonify(self.body())
        response.status_code=self.status
        for name,value in self.headers.items():
            response.headers[name]=value
        return response
