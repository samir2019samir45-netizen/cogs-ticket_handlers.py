import discord
from discord.ext import commands
import os
from datetime import datetime
import config

class TicketTranscript(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def generate_transcript(self, channel, ticket_data, close_reason, closer):
        """Generate HTML and text transcripts of the ticket"""
        
        messages = []
        async for message in channel.history(limit=2000, oldest_first=True):
            messages.append({
                'author': str(message.author),
                'author_avatar': message.author.display_avatar.url,
                'content': message.content,
                'timestamp': message.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                'attachments': [att.url for att in message.attachments]
            })
        
        guild = channel.guild
        user = guild.get_member(int(ticket_data['user_id']))
        user_name = str(user) if user else "Unknown User"
        
        # Generate HTML transcript
        html_transcript = self.generate_html_transcript(
            messages, ticket_data, user_name, close_reason, str(closer), guild
        )
        
        filename_base = f"transcript_{ticket_data['ticket_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        html_path = f"transcripts/{filename_base}.html"
        os.makedirs("transcripts", exist_ok=True)
        
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_transcript)
        
        # Log Channel
        guild_config = self.bot.guild_configs.get(guild.id)
        if guild_config and guild_config.get('log_channel_id'):
            log_channel = guild.get_channel(guild_config['log_channel_id'])
            if log_channel:
                closer_mention = closer.mention if isinstance(closer, discord.Member) else str(closer)
                embed = discord.Embed(
                    title=f"🔒 TG Store | Ticket Closed — {ticket_data['ticket_id']}",
                    color=discord.Color.red(),
                    timestamp=datetime.now()
                )
                embed.set_author(name=user_name, icon_url=user.display_avatar.url if user else None)
                embed.add_field(name="Type", value=ticket_data['type'], inline=True)
                embed.add_field(name="Closed By", value=closer_mention, inline=True)
                if ticket_data.get('claimed_by'):
                    claimed_by_user = guild.get_member(ticket_data['claimed_by'])
                    embed.add_field(name="Handled By", value=claimed_by_user.mention if claimed_by_user else "Unknown", inline=True)
                embed.add_field(name="Reason", value=close_reason, inline=False)
                await log_channel.send(embed=embed, file=discord.File(html_path))
        
        # DM User
        if user:
            try:
                dm_embed = discord.Embed(
                    title=f"🛍️ TG Store | Ticket Closed",
                    description=f"Salam! Your ticket `{ticket_data['ticket_id']}` has been closed in **TG Store**.\n**Reason:** {close_reason}\n\n📄 Your transcript is attached below for your records.",
                    color=discord.Color.blurple()
                )
                dm_embed.set_footer(text="TG Store • Thank you for your support!")
                dm_embed.add_field(name="Rate Support", value="Please rate the support you received below:", inline=False)
                view = RatingView(self.bot, guild, ticket_data)
                await user.send(embed=dm_embed, file=discord.File(html_path), view=view)
            except:
                pass
        
        os.remove(html_path)
    
    def generate_html_transcript(self, messages, ticket_data, user_name, close_reason, closer_name, guild):
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>TG Store | Ticket Transcript — {ticket_data['ticket_id']}</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #1a1b1e; color: #dcddde; padding: 20px; }}
        .container {{ max-width: 800px; margin: auto; }}
        .header {{ background: linear-gradient(135deg, #1e1f22, #2b2d31); padding: 20px; border-radius: 12px; margin-bottom: 20px; border-left: 5px solid #FFD700; display: flex; align-items: center; box-shadow: 0 4px 15px rgba(0,0,0,0.4); }}
        .header img {{ width: 60px; height: 60px; border-radius: 50%; margin-right: 20px; }}
        .header h1 {{ margin: 0; font-size: 1.6em; color: #FFD700; }}
        .header .brand {{ font-size: 0.85em; color: #b9bbbe; margin-top: 4px; }}
        .info {{ background-color: #2b2d31; padding: 15px; border-radius: 8px; margin-bottom: 20px; font-size: 0.9em; border-left: 3px solid #5865F2; }}
        .info p {{ margin: 5px 0; }}
        .message {{ display: flex; margin-bottom: 15px; padding: 10px; border-radius: 8px; background-color: #313338; align-items: flex-start; }}
        .message-avatar img {{ width: 40px; height: 40px; border-radius: 50%; margin-right: 15px; }}
        .message-content {{ flex-grow: 1; }}
        .author {{ font-weight: bold; color: #fff; font-size: 1.1em; }}
        .timestamp {{ color: #72767d; font-size: 0.8em; margin-left: 10px; }}
        .content {{ margin-top: 5px; white-space: pre-wrap; word-wrap: break-word; }}
        .attachment a {{ color: #00b0f4; }}
        .footer {{ text-align: center; margin-top: 30px; color: #72767d; font-size: 0.8em; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <img src="{guild.icon.url if guild.icon else ''}" alt="Server Icon">
            <div>
                <h1>🛍️ TG Store</h1>
                <p class="brand">Ticket Transcript • {ticket_data['ticket_id']}</p>
                <p style="color: #72767d; margin:0; font-size:0.8em;">{guild.name}</p>
            </div>
        </div>
        <div class="info">
            <p><strong>User:</strong> {user_name}</p>
            <p><strong>Type:</strong> {ticket_data['type']}</p>
            <p><strong>Closed By:</strong> {closer_name}</p>
            <p><strong>Reason:</strong> {close_reason}</p>
        </div>
        <div class="messages">
"""
        for msg in messages:
            html += f"""
            <div class="message">
                <div class="message-avatar">
                    <img src="{msg['author_avatar']}" alt="Avatar">
                </div>
                <div class="message-content">
                    <div>
                        <span class="author">{msg['author']}</span>
                        <span class="timestamp">{msg['timestamp']}</span>
                    </div>
                    <div class="content">{msg['content']}</div>
"""
            if msg['attachments']:
                html += '<div class="attachments" style="margin-top: 5px;">'
                for att in msg['attachments']:
                    html += f'<div class="attachment">📎 <a href="{att}" target="_blank">Attachment</a></div>'
                html += '</div>'
            html += "</div></div>"
            
        html += """
        </div>
        <div class="footer">
            <p>🛍️ TG Store • Transcript generated automatically</p>
        </div>
    </div>
</body>
</html>"""
        return html

class RatingView(discord.ui.View):
    def __init__(self, bot, guild, ticket_data):
        super().__init__(timeout=None)
        self.bot = bot
        self.guild = guild
        self.ticket_data = ticket_data

    async def submit_rating(self, interaction: discord.Interaction, rating: int):
        # 1. Update DB
        async with self.bot.db.execute("UPDATE tickets SET rating = ? WHERE ticket_id = ?", (rating, self.ticket_data['ticket_id'])):
            await self.bot.db.commit()

        # 2. Disable buttons
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(view=self)

        # 3. Send to Rating Channel
        guild_config = self.bot.guild_configs.get(self.guild.id)
        if guild_config and guild_config.get('rating_channel_id'):
            rating_channel = self.guild.get_channel(guild_config['rating_channel_id'])
            if rating_channel:
                stars = "⭐" * rating
                
                embed = discord.Embed(title="🌟 TG Store | New Staff Rating", color=discord.Color.gold(), timestamp=datetime.now())
                embed.set_footer(text="TG Store • Rating System")
                embed.set_thumbnail(url=interaction.user.display_avatar.url)
                embed.add_field(name="Rating", value=f"{stars} ({rating}/5)", inline=False)
                embed.add_field(name="User", value=f"<@{self.ticket_data['user_id']}>", inline=True)
                embed.add_field(name="Ticket ID", value=f"`{self.ticket_data['ticket_id']}`", inline=True)
                
                if self.ticket_data.get('claimed_by'):
                    embed.add_field(name="Handled By", value=f"<@{self.ticket_data['claimed_by']}>", inline=True)
                else:
                    embed.add_field(name="Handled By", value="Not Claimed", inline=True)
                    
                await rating_channel.send(embed=embed)
        
        await interaction.followup.send(f"⭐ Thank you for rating **TG Store** {rating}/5 stars! We appreciate your feedback 🙏", ephemeral=True)

    @discord.ui.button(label="1", style=discord.ButtonStyle.secondary, emoji="⭐")
    async def star1(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.submit_rating(interaction, 1)
    @discord.ui.button(label="2", style=discord.ButtonStyle.secondary, emoji="⭐")
    async def star2(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.submit_rating(interaction, 2)
    @discord.ui.button(label="3", style=discord.ButtonStyle.secondary, emoji="⭐")
    async def star3(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.submit_rating(interaction, 3)
    @discord.ui.button(label="4", style=discord.ButtonStyle.secondary, emoji="⭐")
    async def star4(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.submit_rating(interaction, 4)
    @discord.ui.button(label="5", style=discord.ButtonStyle.success, emoji="⭐")
    async def star5(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.submit_rating(interaction, 5)

async def setup(bot):
    await bot.add_cog(TicketTranscript(bot))
