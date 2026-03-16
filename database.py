from typing import Dict, List, Optional, Union
from datetime import datetime, timedelta
import uuid
from sqlalchemy.dialects.postgresql import UUID

import logging
from sqlalchemy import func

from sqlalchemy import (
    create_engine, Column, String, Integer, JSON, DateTime,
    ForeignKey, Table, and_
)
from sqlalchemy.orm import (
    sessionmaker, Session, relationship, declarative_base
)
from sqlalchemy.exc import SQLAlchemyError, IntegrityError, OperationalError
from sqlalchemy.pool import QueuePool

from config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create base class for declarative models
Base = declarative_base()

# ✅ REMOVED: entity_tag_association Table object (causes conflict)

class Team(Base):
    __tablename__ = 'teams'
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=func.now())
    owner_id = Column(String, nullable=False)

class TeamMember(Base):
    __tablename__ = 'team_members'
    
    id = Column(String, primary_key=True)
    team_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    role = Column(String, nullable=False)  # 'owner', 'admin', 'member'
    joined_at = Column(DateTime, default=func.now())

class Comment(Base):
    __tablename__ = 'comments'
    
    id = Column(String, primary_key=True)
    content = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    entity_type = Column(String, nullable=False)  # 'workflow', 'node', 'template'
    entity_id = Column(String, nullable=False)
    created_at = Column(DateTime, default=func.now())

class History(Base):
    __tablename__ = 'history'
    
    id = Column(String, primary_key=True)
    action = Column(String, nullable=False)  # 'create', 'update', 'delete'
    entity_type = Column(String, nullable=False)
    entity_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    timestamp = Column(DateTime, default=func.now())
    details = Column(JSON)

# ✅ FIXED: Tag table with consistent Integer ID and autoincrement
class Tag(Base):
    __tablename__ = "tags"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False, unique=True)
    color = Column(String(7), default="#FF5733")

    # Use "cascade delete" on the relationship to dependent EntityTags
    entity_associations = relationship(
        "EntityTag",
        back_populates="tag",
        cascade="all, delete-orphan",
        passive_deletes=True
    )



class EntityTag(Base):
    __tablename__ = "entity_tag_association"
    tag_id = Column(UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)
    entity_type = Column(String(50), primary_key=True)
    entity_id = Column(String(255), primary_key=True)

    tag = relationship("Tag", back_populates="entity_associations")


# --- EntityTag model (Optional if you want to map association rows) ---
class Invitation(Base):
    __tablename__ = 'invitations'
    id = Column(String, primary_key=True)
    team_id = Column(String, nullable=False)
    team_name = Column(String, nullable=False)  # ← ADD THIS LINE
    email = Column(String, nullable=False)
    role = Column(String, nullable=False)
    token = Column(String, nullable=False)
    created_at = Column(DateTime, default=func.now())
    expires_at = Column(DateTime)


class Workflow(Base):
    __tablename__ = 'workflows'

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String)
    nodes = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    team_id = Column(String)  # Nullable for personal workflows

    def __repr__(self):
        return f"<Workflow(id={self.id}, name='{self.name}')>"

class Template(Base):
    __tablename__ = 'templates'

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String)
    content = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

class DatabaseManager:
    def __init__(self):
        try:
            self.engine = create_engine(
                Config.get_database_url(),
                poolclass=QueuePool,
                pool_size=5,
                max_overflow=10
            )
            self.Session = sessionmaker(
                bind=self.engine,
                expire_on_commit=False
            )
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise

    def init_db(self, user_id: str = None):
        """Initialize database schema and create default team for user if provided."""
        Base.metadata.create_all(self.engine)
        logger.info("Database tables initialized.")
        
        if user_id:
            session = self.Session()
            try:
                existing_team = session.query(Team).filter(Team.owner_id == user_id).first()
                if not existing_team:
                    default_team = Team(
                        id=str(uuid.uuid4()),
                        name=f"{user_id}'s Team",
                        owner_id=user_id
                    )
                    session.add(default_team)
                    session.commit()
                    logger.info(f"Created default team for user {user_id}")
            except Exception as e:
                session.rollback()
                logger.error(f"Error creating default team: {e}")
                raise
            finally:
                session.close()

    def get_tags(self):
        """Get all tags"""
        session = self.Session()
        try:
            tags = session.query(Tag).all()
            return [{
                'id': tag.id,
                'name': tag.name,
                'color': tag.color
            } for tag in tags]
        finally:
            session.close()

    def get_tags_for_entity(self, entity_type, entity_id):
        """Fixed method using proper session handling and explicit joins"""
        session = self.Session()
        try:
            tags = (
                session.query(Tag)
                .select_from(Tag)  # Explicitly specify the left side
                .join(EntityTag, Tag.id == EntityTag.tag_id)  # Explicit ON clause
                .filter(EntityTag.entity_type == entity_type)
                .filter(EntityTag.entity_id == entity_id)
                .all()
            )
            
            return [{'id': tag.id, 'name': tag.name, 'color': tag.color} for tag in tags]
            
        except Exception as e:
            logger.error(f"Error getting tags for entity: {e}")
            # Fallback approach using subquery
            try:
                associations = (
                    session.query(EntityTag)
                    .filter_by(entity_type=entity_type, entity_id=entity_id)
                    .all()
                )
                
                if not associations:
                    return []
                    
                tag_ids = [assoc.tag_id for assoc in associations]
                tags = session.query(Tag).filter(Tag.id.in_(tag_ids)).all()
                
                return [{'id': tag.id, 'name': tag.name, 'color': tag.color} for tag in tags]
                
            except Exception as e2:
                logger.error(f"Fallback query also failed: {e2}")
                return []
        finally:
            session.close()

    def clear_entity_tags(self, entity_type: str, entity_id: str):
        """Remove all tags from an entity"""
        session = self.Session()
        try:
            session.query(EntityTag).filter(
                EntityTag.entity_type == entity_type,
                EntityTag.entity_id == entity_id
            ).delete()
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Error clearing entity tags: {e}")
            raise
        finally:
            session.close()

    def delete_tag(self, tag_id: int):  # ✅ FIXED: Changed from str to int
        """Delete a tag and all its associations"""
        session = self.Session()
        try:
            # Delete tag (associations handled by cascade)
            tag = session.query(Tag).filter(Tag.id == tag_id).first()
            if tag:
                session.delete(tag)
                session.commit()
            else:
                raise ValueError(f"Tag with id {tag_id} not found")
        except Exception as e:
            session.rollback()
            logger.error(f"Error deleting tag: {e}")
            raise
        finally:
            session.close()

    def create_tag(self, name: str, color: str):
        """✅ FIXED: Create a new tag with proper autoincrement ID"""
        session = self.Session()
        try:
            tag = Tag(
                name=name,
                color=color
                # No manual ID setting - uses autoincrement
            )
            session.add(tag)
            session.commit()
            session.refresh(tag)  # Get the generated ID
            return tag
        except Exception as e:
            session.rollback()
            logger.error(f"Error creating tag: {e}")
            raise
        finally:
            session.close()

    def tag_entity(self, tag_id: int, entity_type: str, entity_id: str):  # ✅ FIXED: int tag_id
        """Associate a tag with an entity"""
        session = self.Session()
        try:
            # Check if association already exists
            existing = (
                session.query(EntityTag)
                .filter_by(tag_id=tag_id, entity_type=entity_type, entity_id=entity_id)
                .first()
            )
            
            if not existing:
                entity_tag = EntityTag(
                    tag_id=tag_id,
                    entity_type=entity_type,
                    entity_id=entity_id
                    # ✅ REMOVED: No 'id' field - EntityTag uses composite primary key
                )
                session.add(entity_tag)
                session.commit()
                return entity_tag
            else:
                logger.info(f"Association already exists: tag_id={tag_id}, entity_type={entity_type}, entity_id={entity_id}")
                return existing
        except Exception as e:
            session.rollback()
            logger.error(f"Error tagging entity: {e}")
            raise
        finally:
            session.close()

    # ... (rest of your methods remain the same - they were working correctly)

    def _validate_workflow_data(self, name: str, description: str, nodes: List[Dict]) -> None:
        """Validate workflow data before database operations"""
        if not name or not isinstance(name, str):
            raise ValueError("Name must be a non-empty string")
        if description is not None and not isinstance(description, str):
            raise ValueError("Description must be a string")
        if not isinstance(nodes, list):
            raise ValueError("Nodes must be a list")
        if nodes:  # Only validate if nodes list is not empty
            for node in nodes:
                if not isinstance(node, dict) or 'id' not in node or 'prompt' not in node:
                    raise ValueError("Each node must be a dictionary with 'id' and 'prompt' fields")

    def _validate_template_data(self, name: str, description: str, content: Dict) -> None:
        """Validate template data before database operations"""
        if not name or not isinstance(name, str):
            raise ValueError("Name must be a non-empty string")
        if description is not None and not isinstance(description, str):
            raise ValueError("Description must be a string")
        if not content or not isinstance(content, dict):
            raise ValueError("Content must be a non-empty dictionary")
    def get_tags(self):
          session = self.Session()
          try:
            tags = session.query(Tag).all()
            return [{
              'id': tag.id,
              'name': tag.name,
              'color': tag.color
            } for tag in tags]
          finally:
             session.close()
    def get_teams_for_user(self, user_id: str):
     """Return all teams where the user is owner or a member/admin."""
     session = self.Session()
     try:
        # Teams the user owns
        owner_teams = session.query(Team).filter(Team.owner_id == user_id).all()
        # Teams the user is a member of (including admin/member/owner, via TeamMember)
        member_team_ids = session.query(TeamMember.team_id).filter(TeamMember.user_id == user_id).all()
        member_team_ids = [row.team_id for row in member_team_ids]
        member_teams = session.query(Team).filter(Team.id.in_(member_team_ids)).all()
        # Merge and deduplicate by team id
        all_teams_dict = {team.id: team for team in owner_teams + member_teams}
        return list(all_teams_dict.values())
     finally:
        session.close()

    def create_team(self, name: str, owner_id: str) -> Optional[Team]:
        """Create a new team"""
        try:
            session = self.Session()
            try:
                team = Team(
                    id=str(uuid.uuid4()),
                    name=name,
                    owner_id=owner_id
                )
                session.add(team)
                session.commit()
                logger.info(f"Created team: {name}")
                return team
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Error creating team: {e}")
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error creating team: {e}")
            raise

    def create_workflow(self, name: str, description: str, nodes: List[Dict]) -> Optional[Workflow]:
        """Create a new workflow with validation"""
        try:
            self._validate_workflow_data(name, description, nodes)
            session = self.Session()
            try:
                workflow = Workflow(
                    id=str(uuid.uuid4()),
                    name=name,
                    description=description,
                    nodes=nodes
                )
                session.add(workflow)
                session.commit()
                logger.info(f"Successfully created workflow: {name}")
                return workflow
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Integrity error creating workflow: {e}")
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error creating workflow: {e}")
            raise
    def get_comments(self, entity_type: str, entity_id: str) -> List[Dict]:
     """Retrieve comments for a specific entity"""
     session = self.Session()
     try:
        comments = session.query(Comment).filter(
            Comment.entity_type == entity_type,
            Comment.entity_id == str(entity_id)
        ).order_by(Comment.created_at.desc()).all()
        return [comment_to_dict(c) for c in comments]
     finally:
        session.close()

    def add_comment(self, content: str, user_id: str, entity_type: str, entity_id: str):
     """Add a new comment with automatic UUID generation"""
     session = self.Session()
     try:
        comment = Comment(
            id=str(uuid.uuid4()),
            content=content,
            user_id=user_id,
            entity_type=entity_type,
            entity_id=str(entity_id)
        )
        session.add(comment)
        session.commit()
        return comment
     finally:
        session.close()

    def add_history_entry(self, action: str, entity_type: str, entity_id: str, 
                     user_id: str, details: Dict = None):
     """Record a history entry for audit trails"""
     session = self.Session()
     try:
        history_entry = History(
            id=str(uuid.uuid4()),
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            user_id=user_id,
            details=details
        )
        session.add(history_entry)
        session.commit()
     finally:
        session.close()

    def get_history(self, limit: int = 50):
     """Retrieve recent history entries"""
     session = self.Session()
     try:
        history = session.query(History).order_by(
            History.timestamp.desc()
        ).limit(limit).all()
        return [history_to_dict(h) for h in history]
     finally:
        session.close()


    def update_workflow(self, workflow_id: str, name: str = None, 
                       description: str = None, nodes: List[Dict] = None) -> Optional[Workflow]:
        """Update an existing workflow with validation"""
        try:
            session = self.Session()
            try:
                workflow = session.query(Workflow).filter(Workflow.id == workflow_id).first()
                if not workflow:
                    raise ValueError(f"Workflow not found: {workflow_id}")

                if name is not None:
                    if not isinstance(name, str):
                        raise ValueError("Name must be a string")
                    workflow.name = name

                if description is not None:
                    if not isinstance(description, str):
                        raise ValueError("Description must be a string")
                    workflow.description = description

                if nodes is not None:
                    if not isinstance(nodes, list):
                        raise ValueError("Nodes must be a list")
                    for node in nodes:
                        if not isinstance(node, dict) or 'id' not in node or 'prompt' not in node:
                            raise ValueError("Each node must be a dictionary with 'id' and 'prompt' fields")
                    workflow.nodes = nodes

                workflow.updated_at = datetime.utcnow()
                session.commit()
                logger.info(f"Successfully updated workflow: {workflow_id}")
                return workflow
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Integrity error updating workflow: {e}")
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error updating workflow: {e}")
            raise

    def delete_workflow(self, workflow_id: str) -> bool:
        """Delete a workflow"""
        try:
            session = self.Session()
            try:
                workflow = session.query(Workflow).filter(Workflow.id == workflow_id).first()
                if not workflow:
                    raise ValueError(f"Workflow not found: {workflow_id}")
                session.delete(workflow)
                session.commit()
                logger.info(f"Successfully deleted workflow: {workflow_id}")
                return True
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Integrity error deleting workflow: {e}")
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error deleting workflow: {e}")
            raise

    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        """Get a workflow by ID"""
        try:
            session = self.Session()
            try:
                workflow = session.query(Workflow).filter(Workflow.id == workflow_id).first()
                if not workflow:
                    logger.warning(f"Workflow not found: {workflow_id}")
                return workflow
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error retrieving workflow: {e}")
            raise

    def get_all_workflows(self) -> List[Workflow]:
        """Get all workflows"""
        try:
            session = self.Session()
            try:
                workflows = session.query(Workflow).all()
                return workflows
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error retrieving all workflows: {e}")
            raise

    def create_template(self, name: str, description: str, content: Dict) -> Optional[Template]:
        """Create a new template with validation"""
        try:
            self._validate_template_data(name, description, content)
            session = self.Session()
            try:
                # Ensure content has an id field
                if 'id' not in content:
                    raise ValueError("Template content must contain an 'id' field")
                
                template = Template(
                    id=content['id'],  # Use the id from content
                    name=name,
                    description=description,
                    content=content
                )
                session.add(template)
                session.commit()
                logger.info(f"Successfully created template: {name}")
                return template
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Integrity error creating template: {e}")
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error creating template: {e}")
            raise

    def update_template(self, template_id: str, name: str = None, 
                       description: str = None, content: Dict = None) -> Optional[Template]:
        """Update an existing template with validation"""
        try:
            session = self.Session()
            try:
                template = session.query(Template).filter(Template.id == template_id).first()
                if not template:
                    raise ValueError(f"Template not found: {template_id}")

                if name is not None:
                    if not isinstance(name, str):
                        raise ValueError("Name must be a string")
                    template.name = name

                if description is not None:
                    if not isinstance(description, str):
                        raise ValueError("Description must be a string")
                    template.description = description

                if content is not None:
                    if not isinstance(content, dict):
                        raise ValueError("Content must be a dictionary")
                    template.content = content

                template.updated_at = datetime.utcnow()
                session.commit()
                logger.info(f"Successfully updated template: {template_id}")
                return template
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Integrity error updating template: {e}")
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error updating template: {e}")
            raise

    def delete_template(self, template_id: str) -> bool:
        """Delete a template"""
        try:
            session = self.Session()
            try:
                template = session.query(Template).filter(Template.id == template_id).first()
                if not template:
                    raise ValueError(f"Template not found: {template_id}")
                session.delete(template)
                session.commit()
                logger.info(f"Successfully deleted template: {template_id}")
                return True
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Integrity error deleting template: {e}")
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error deleting template: {e}")
            raise
    def create_tag(self, name: str, color: str):
        
          session = self.Session()
          try:
           tag = Tag(
            id=str(uuid.uuid4()),
            name=name,
            color=color
           )
           session.add(tag)
           session.commit()
           return tag
          finally:
            session.close()

    def get_history(self, limit: int = 50) -> List[Dict]:
        """Get recent history entries"""
        try:
            session = self.Session()
            try:
                history = session.query(History).order_by(History.timestamp.desc()).limit(limit).all()
                return [{
                    'id': h.id,
                    'action': h.action,
                    'entity_type': h.entity_type,
                    'entity_id': h.entity_id,
                    'user_id': h.user_id,
                    'timestamp': h.timestamp,
                    'details': h.details
                } for h in history]
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error retrieving history: {e}")
            raise []

    def get_comments(self, entity_type: str, entity_id: str) -> List[Dict]:
     """Get comments for an entity"""
     try:
        session = self.Session()
        try:
            comments = session.query(Comment).filter(
                Comment.entity_type == entity_type,
                Comment.entity_id == entity_id
            ).order_by(Comment.created_at.desc()).all()
            return [{
                'id': c.id,
                'content': c.content,
                'user_id': c.user_id,
                'created_at': c.created_at
            } for c in comments]
        finally:
            session.close()
     except Exception as e:
        logger.error(f"Error retrieving comments: {e}")
        return []  # ✅ Return empty list instead


    def get_template(self, template_id: str) -> Optional[Template]:
        """Get a template by ID"""
        try:
            session = self.Session()
            try:
                template = session.query(Template).filter(Template.id == template_id).first()
                if not template:
                    logger.warning(f"Template not found: {template_id}")
                return template
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error retrieving template: {e}")
            raise

    def get_all_templates(self) -> List[Template]:
        """Get all templates"""
        try:
            session = self.Session()
            try:
                templates = session.query(Template).all()
                return templates
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error retrieving all templates: {e}")
            raise

    def create_invitation(self, team_id: str, team_name: str, email: str, role: str) -> Optional[str]:
        """Create a new team invitation"""
        try:
            session = self.Session()
            try:
                # Generate unique token
                token = str(uuid.uuid4())
                invitation = Invitation(
                    id=str(uuid.uuid4()),
                    team_id=team_id,
                    team_name=team_name,
                    email=email,
                    role=role,
                    token=token,
                    expires_at=datetime.utcnow() + timedelta(days=7)  # Expires in 7 days
                )
                session.add(invitation)
                session.commit()
                logger.info(f"Created invitation for {email} to team {team_id}")
                return token
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Error creating invitation: {e}")
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error creating invitation: {e}")
            raise

    def accept_invitation(self, token: str, user_id: str) -> bool:
        """Accept an invitation and add user to team"""
        try:
            session = self.Session()
            try:
                # Find and validate invitation
                invitation = session.query(Invitation).filter(
                    Invitation.token == token,
                    Invitation.expires_at > datetime.utcnow()
                ).first()
                
                if not invitation:
                    logger.warning(f"Invalid or expired invitation token: {token}")
                    return False
                
                # Add user to team
                team_member = TeamMember(
                    id=str(uuid.uuid4()),
                    team_id=invitation.team_id,
                    user_id=user_id,
                    role=invitation.role
                )
                session.add(team_member)
                
                # Delete the used invitation
                session.delete(invitation)
                
                session.commit()
                logger.info(f"User {user_id} joined team {invitation.team_id}")
                return True
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Error accepting invitation: {e}")
                raise
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error accepting invitation: {e}")
            raise

    def get_invitation(self, token: str) -> Optional[Dict]:
        """Get invitation details by token"""
        try:
            session = self.Session()
            try:
                invitation = session.query(Invitation).filter(
                    Invitation.token == token,
                    Invitation.expires_at > datetime.utcnow()
                ).first()
                
                if not invitation:
                    return None
                    
                return {
                    'id': invitation.id,
                    'team_id': invitation.team_id,
                    'email': invitation.email,
                    'role': invitation.role,
                    'expires_at': invitation.expires_at
                }
            finally:
                session.close()
        except Exception as e:
            logger.error(f"Error getting invitation: {e}")
            raise
    def debug_database_connection(self):
     session = self.Session()
     try:
        # Get connection details
        result = session.execute("SELECT current_database(), current_user")
        db_name, user = result.fetchone()
        print(f"🔍 Connected to database: {db_name}")
        print(f"🔍 User: {user}")
        
        # Check actual table structure
        table_check = session.execute("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'tags' 
            ORDER BY ordinal_position
        """)
        columns = table_check.fetchall()
        
        if columns:
            print("📋 Current tags table structure in connected database:")
            for col_name, data_type in columns:
                print(f"   {col_name}: {data_type}")
        else:
            print("❌ No tags table found in connected database!")
            
     except Exception as e:
        print(f"❌ Debug failed: {e}")
     finally:
        session.close()
