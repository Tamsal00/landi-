class DataRouter:
    apps_in_data_project = {'maps', 'modules'}

    def db_for_read(self, model, **hints):
        if model._meta.app_label in self.apps_in_data_project:
            return 'data_project'
        return 'default'

    def db_for_write(self, model, **hints):
        if model._meta.app_label in self.apps_in_data_project:
            return 'data_project'
        return 'default'

    def allow_relation(self, obj1, obj2, **hints):
        if (
            obj1._meta.app_label in self.apps_in_data_project and
            obj2._meta.app_label in self.apps_in_data_project
        ):
            return True
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label in self.apps_in_data_project:
            return db == 'data_project'
        return db == 'default'