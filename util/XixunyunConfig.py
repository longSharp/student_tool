
class XixunyunConfig:
    def __init__(self, username, password, school_id, token, user_info):
        self.token = token
        self.username = username
        self.password = password
        self.school_id = school_id
        self.user_info = user_info
        if user_info is None:
            self.user_info = {}
        self.job_name = None

    def get_user_info(self, key):
        return self.user_info[key]

    def set_token(self, token):
        self.token = token

    def set_login_info(self, login_info):
        self.token = login_info['token']
        self.user_info['login_info'] = login_info

    def set_base_info(self, base_info):
        self.job_name = base_info['job_name']
        self.user_info['base_info'] = base_info

    def get_login_info_value(self, key):
        return self.user_info['login_info'][key]

    def get_base_info_value(self, key):
        return self.user_info['base_info'][key]
